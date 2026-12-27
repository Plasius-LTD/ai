"""Shared-process policy contracts; no GPU/model is loaded by these tests."""
import unittest
from unittest.mock import Mock
import shared_resource_guard as guard


class SharedResourceGuardTests(unittest.TestCase):
    def budget(self):
        return {'id':'cpu-test','mode':'shared','authorizationRef':'CPU contract, not an exclusive reservation','startUtcMs':1000,'endUtcMs':10000}

    def test_budget_is_explicit_bounded_and_does_not_claim_exclusivity(self):
        self.assertEqual(guard.validate_budget(self.budget(),2000),8000)
        for value in [{'mode':'exclusive'},{'endUtcMs':1000},{'endUtcMs':700000},{'authorizationRef':''},{'startUtcMs':True},{'id':None},{'endUtcMs':float('inf')}]:
            with self.assertRaises(ValueError):guard.validate_budget({**self.budget(),**value},2000)
        for now in [0,10000,float('nan'),True]:
            with self.assertRaises(ValueError):guard.validate_budget(self.budget(),now)
        with self.assertRaises(ValueError):guard.validate_budget({**self.budget(),'confirmed':True},2000)

    def child(self, codes):
        class Child:
            pid=1234
            def poll(self):return codes.pop(0) if len(codes)>1 else codes[0]
        return Child()

    def test_declared_training_limit_does_not_relax_default_inference_budget(self):
        long={**self.budget(),'endUtcMs':4501000}
        with self.assertRaises(ValueError):guard.validate_budget(long,2000)
        self.assertEqual(guard.validate_budget(long,2000,4500000),4499000)
        for cap in [None,True,0,-1,4500001]:
            with self.assertRaises(ValueError):guard.validate_budget(long,2000,cap)

    def test_foreign_python_is_recorded_without_blocking_or_filtering_inventory(self):
        child=self.child([None,None,0]);start=Mock(return_value=child);stop=Mock();verify=Mock();events=[]
        rows={99:{'pid':99,'ppid':1,'comm':'Python','commDigest':'digest','candidate':True}}
        original=dict(rows[99])
        result=guard.run_guarded(['cpu-test'],self.budget(),{'source':'hash'},verify,stop,lambda:rows,clock=lambda:2,monotonic=lambda:2,starter=start,sleep=lambda t:None,observe=events.append)
        self.assertEqual(result['status'],'finished');self.assertEqual(result['resourceMode'],'shared')
        self.assertEqual(result['maxOtherCandidates'],1);self.assertEqual(rows[99],original)
        self.assertTrue(any(e.get('otherCandidates') for e in events));self.assertFalse(result['exclusiveResourceClaim'])
        stop.assert_not_called();self.assertTrue(start.call_args.kwargs['start_new_session']);self.assertGreaterEqual(verify.call_count,2)

    def test_unavailable_telemetry_and_observer_failure_do_not_block_work(self):
        child=self.child([None,0]);stop=Mock()
        result=guard.run_guarded(['cpu-test'],self.budget(),{'s':'h'},lambda s:None,stop,Mock(side_effect=OSError('not available')),clock=lambda:2,monotonic=lambda:2,starter=lambda *a,**k:child,sleep=lambda t:None,observe=Mock(side_effect=OSError('log unavailable')))
        self.assertEqual(result['status'],'finished');self.assertGreater(result['observationErrors'],0);stop.assert_not_called()

    def test_wall_and_monotonic_budget_end_and_reversed_time_stop_only_owned_child(self):
        for clock,monotonic in [(iter([2,11]),lambda:2),(iter([2,1.5]),lambda:2),(iter([2,2]),iter([2,12]).__next__)]:
            child=self.child([None]);stop=Mock(side_effect=lambda c:None)
            result=guard.run_guarded(['cpu-test'],self.budget(),{'s':'h'},lambda s:None,stop,lambda:{},clock=clock.__next__,monotonic=monotonic,starter=lambda *a,**k:child,sleep=lambda t:None)
            self.assertEqual(result['status'],'stopped');stop.assert_called_once_with(child)
            self.assertIn(result['reason'],['run-budget-ended','clock-reversed'])

    def test_source_failure_stops_before_start_or_reports_failed_completed_worker(self):
        start=Mock();stop=Mock()
        with self.assertRaises(RuntimeError):
            guard.run_guarded(['cpu'],self.budget(),{'s':'h'},Mock(side_effect=RuntimeError('source drift')),stop,lambda:{},clock=lambda:2,monotonic=lambda:2,starter=start)
        start.assert_not_called();stop.assert_not_called()
        child=self.child([0]);verify=Mock(side_effect=[None,RuntimeError('post source drift')])
        result=guard.run_guarded(['cpu'],self.budget(),{'s':'h'},verify,stop,lambda:{},clock=lambda:2,monotonic=lambda:2,starter=lambda *a,**k:child)
        self.assertEqual(result['status'],'failed');self.assertIn('source',result['reason'])

    def test_worker_failure_is_not_hidden_and_owned_cleanup_is_retained(self):
        child=self.child([7]);stop=Mock()
        result=guard.run_guarded(['cpu'],self.budget(),{'s':'h'},lambda s:None,stop,lambda:{},clock=lambda:2,monotonic=lambda:2,starter=lambda *a,**k:child)
        self.assertEqual(result['status'],'failed');self.assertEqual(result['exitCode'],7);self.assertFalse(result['qualified']);stop.assert_not_called()

    def test_live_source_drift_and_cleanup_failure_remain_failures(self):
        child=self.child([None]);stop=Mock();clock=iter([2,4])
        result=guard.run_guarded(['cpu'],self.budget(),{'s':'h'},Mock(side_effect=[None,RuntimeError('live source drift')]),stop,lambda:{},clock=clock.__next__,monotonic=lambda:2,starter=lambda *a,**k:child)
        self.assertEqual(result['status'],'failed');stop.assert_called_once_with(child)
        child=self.child([None]);clock=iter([2,11])
        result=guard.run_guarded(['cpu'],self.budget(),{'s':'h'},lambda s:None,Mock(side_effect=RuntimeError('owned cleanup failed')),lambda:{},clock=clock.__next__,monotonic=lambda:2,starter=lambda *a,**k:child)
        self.assertEqual(result['status'],'failed');self.assertFalse(result['cleanupSucceeded']);self.assertIn('owned-cleanup-failure',result['reason'])

    def test_operator_interrupt_is_recorded_and_closes_only_owned_worker(self):
        child=self.child([None]);stop=Mock()
        result=guard.run_guarded(['cpu'],self.budget(),{'s':'h'},lambda s:None,stop,Mock(side_effect=KeyboardInterrupt()),clock=lambda:2,monotonic=lambda:2,starter=lambda *a,**k:child)
        self.assertEqual(result['status'],'stopped');self.assertEqual(result['reason'],'operator-interrupted');stop.assert_called_once_with(child)


if __name__=='__main__':unittest.main()
