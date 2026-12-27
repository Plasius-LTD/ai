"""CPU-only shape-bucket contracts, never performance/model evidence."""
import copy
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch
import bucket_probe as bucket
import context_probe as probe
import test_parameter_blends
from test_training import Tokenizer
import training
import protocol


class BucketProbeTests(unittest.TestCase):
    def fixture(self,root):
        helper=test_parameter_blends.ParameterBlendTests();self.addCleanup(helper.doCleanups)
        _,args=helper.fixture(root);gs=probe.read(root/'trial/study.json');f,_=bucket.dependencies(gs)
        cp=root/'trial/train';cfg=gs['config'];ad=f.development_admission(cfg,gs['baseFiles'],cp,{'id':'cpu-control'})
        dest=root/'trial/evaluate';dest.mkdir();probe.write(dest/'admission.json',ad)
        rows=training.read_rows(Path(cfg['dataRoot'])/'development.jsonl');raw=[]
        summary=f.evaluation.evaluate_rows(rows,Tokenizer(),lambda packed:{'scores':list(range(len(packed['positions']))),'actualBackbonePythonForwards':1},raw.append)
        (dest/'raw.jsonl').write_text(''.join(protocol.canonical(r)+'\n' for r in raw))
        summary.update(version=f.evaluation.VERSION,completeDevelopment=True,expectedDevelopmentRows=len(rows),sourceIntegrityAfter=True,rawSha256=probe.sha(dest/'raw.jsonl'),checkpointWeightsSha256=ad['checkpointWeightsSha256'],checkpointMetadataSha256=ad['checkpointMetadataSha256'],configDigest=ad['configDigest'],sourceDigest=ad['sourceDigest'],dataDigest=ad['dataDigest'])
        probe.write(dest/'summary.json',summary)
        params=(root/'trial/study.json',probe.sha(root/'trial/study.json'))
        return bucket.prepare(*params,root/'bucket'),params

    def budget(self):
        import time
        now=time.time()*1000
        return {'id':'cpu-budget','mode':'shared','authorizationRef':'CPU contract test','startUtcMs':now-1,'endUtcMs':now+60000}

    def test_future_padding_preserves_every_original_token_and_mapping(self):
        packed={'tokens':list(range(1093)),'positions':[1000,1092],'ranges':[[0,2]],'contextTokens':900,'packetDigest':'same'}
        before=copy.deepcopy(packed)
        for size,length in [(32,1120),(64,1152)]:
            out=bucket.padded(packed,size,4096)
            self.assertEqual(len(out['tokens']),length);self.assertEqual(out['tokens'][:1093],packed['tokens'])
            self.assertEqual(out['tokens'][1093:],[0]*(length-1093))
            self.assertEqual({k:v for k,v in out.items() if k!='tokens'},{k:v for k,v in packed.items() if k!='tokens'})
        self.assertEqual(packed,before)
        self.assertEqual(bucket.padded({**packed,'tokens':[1]*4096},64,4096)['tokens'],[1]*4096)
        for bad,size,cap in [({**packed,'tokens':[]},32,4096),(packed,16,4096),(packed,True,4096),(packed,64,1100),({**packed,'positions':[1093]},32,4096),({**packed,'tokens':[True]},32,4096)]:
            with self.assertRaises(ValueError):bucket.padded(bad,size,cap)

    def test_rehashed_incompatible_control_schema_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,_=self.fixture(root)
            summary=probe.read(root/'trial/evaluate/summary.json');summary['version']='other'
            probe.write(root/'trial/evaluate/summary.json',summary)
            s['controlSummarySha256']=probe.sha(root/'trial/evaluate/summary.json')
            with self.assertRaises(ValueError):bucket.verify(s)

    def test_complete_control_source_and_model_bindings_reject_drift(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,args=self.fixture(root);bucket.verify(s)
            self.assertEqual(s['profiles'],{'bucket32':32,'bucket64':64});self.assertEqual(s['rows'],60)
            self.assertFalse(s['qualified'])
            with self.assertRaises(FileExistsError):bucket.prepare(*args,root/'bucket')
            for edit in [{'rows':6},{'qualified':True},{'profiles':{'other':128}},{'sources':{}}]:
                with self.assertRaises((ValueError,RuntimeError)):bucket.verify({**s,**edit})
            actual_sha=bucket.sha
            def drift(path):return '0'*64 if Path(path).resolve()==Path(bucket.__file__).resolve() else actual_sha(path)
            with patch.object(bucket,'sha',side_effect=drift),patch.object(bucket,'dependencies') as loader:
                with self.assertRaises(RuntimeError):bucket.verify(s)
                loader.assert_not_called()
            raw=training.read_rows(root/'trial/evaluate/raw.jsonl');raw[0]['packet']['context']='changed'
            (root/'trial/evaluate/raw.jsonl').write_text(''.join(protocol.canonical(r)+'\n' for r in raw))
            summary=probe.read(root/'trial/evaluate/summary.json');summary['rawSha256']=probe.sha(root/'trial/evaluate/raw.jsonl');probe.write(root/'trial/evaluate/summary.json',summary)
            with self.assertRaises((ValueError,RuntimeError)):bucket.verify(s)

    def test_diagnostic_retains_raw_tokens_decisions_comparison_and_cleanup(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,_=self.fixture(root)
            runtime=types.SimpleNamespace(tokenizer=Tokenizer(),backend='cpu-double',closed=False)
            def close():runtime.closed=True
            runtime.close=close
            def score(packed,positions):
                self.assertEqual(len(packed['tokens'])%32,0);self.assertEqual(positions,packed['positions'])
                return {'scores':list(range(len(positions))),'actualBackbonePythonForwards':1}
            runtime.score=score
            result=bucket.diagnostic(s,'bucket32',self.budget(),root/'diagnostic',loader=lambda *_:runtime)
            self.assertTrue(runtime.closed);self.assertEqual(result['rows'],60)
            self.assertEqual(result['sameFieldsAsControl'],60);self.assertEqual(result['sameIRAsControl'],60)
            rows=training.read_rows(root/'diagnostic/raw.jsonl')
            self.assertTrue(all(r['computeAccounting']['encodedTokens']==r['inputTokens'] for r in rows))
            self.assertTrue(all(r['computeAccounting']['processedTokens']%32==0 for r in rows))
            self.assertEqual(result['maxAbsoluteScoreDifference'],0)
            with self.assertRaises(FileExistsError):bucket.diagnostic(s,'bucket32',self.budget(),root/'diagnostic',loader=lambda *_:runtime)
            with self.assertRaises(ValueError):bucket.diagnostic(s,'other',self.budget(),root/'wrong',loader=lambda *_:runtime)
            with self.assertRaises(RuntimeError):bucket.diagnostic(s,'bucket64',self.budget(),root/'failed',loader=lambda *_:(_ for _ in ()).throw(RuntimeError('CPU load fail')))
            self.assertFalse(probe.read(root/'failed/completion.json')['summaryWritten'])

    def test_score_failures_and_post_run_drift_remain_visible(self):
        for case in ['forward','drift']:
            with self.subTest(case=case),tempfile.TemporaryDirectory() as td:
                root=Path(td);s,_=self.fixture(root);f,*_=bucket.verify(s);closed=[]
                def score(packed,positions):
                    if case=='forward':raise f.evaluation.ForwardFailure('CPU forward failure',0)
                    (root/'trial/train/model.safetensors').write_text('changed-during-run')
                    return {'scores':list(range(len(positions))),'actualBackbonePythonForwards':1}
                runtime=types.SimpleNamespace(tokenizer=Tokenizer(),backend='cpu-double',score=score,close=lambda:closed.append(True))
                if case=='forward':
                    result=bucket.diagnostic(s,'bucket64',self.budget(),root/'run',loader=lambda *_:runtime)
                    self.assertEqual(result['errorRows'],60);self.assertEqual(result['comparableScoreRows'],0)
                    self.assertTrue(all(r['computeAccounting']['processedTokens'] is None for r in training.read_rows(root/'run/raw.jsonl')))
                else:
                    with self.assertRaises(RuntimeError):bucket.diagnostic(s,'bucket64',self.budget(),root/'run',loader=lambda *_:runtime)
                    self.assertFalse(probe.read(root/'run/completion.json')['summaryWritten'])
                self.assertEqual(closed,[True]);self.assertEqual(len(training.read_rows(root/'run/raw.jsonl')),60)
        for a,b in [(None,[1]),([1],[1,2]),([float('inf')],[1]),([True],[1])]:self.assertIsNone(bucket.score_difference(a,b))
        self.assertEqual(bucket.score_difference([1.,3.],[1.,2.]),1.)

    def test_cli_source_budget_immutability_and_guard_receipts(self):
        import sys
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,args=self.fixture(root);study=root/'bucket/study.json';budget=root/'budget.json';probe.write(budget,self.budget())
            for argv in [['bucket','prepare'],['bucket','run']]:
                with patch.object(sys,'argv',argv),self.assertRaises(SystemExit):bucket.main()
            argv=['bucket','prepare','--g-study',str(args[0]),'--g-sha',args[1],'--destination',str(root/'cli')]
            with patch.object(sys,'argv',argv):bucket.main()
            base=['bucket','run','--study',str(study),'--expected-sha',probe.sha(study),'--budget',str(budget)]
            def finish(*args,**kwargs):
                kwargs['observe']({'mode':'shared','otherCandidateCount':1});return {'status':'finished','qualified':False}
            with patch.object(sys,'argv',base+['--arm','bucket32']),patch.object(bucket.guard,'run_guarded',side_effect=finish) as guard:
                bucket.main();self.assertEqual(guard.call_args.args[2],s['sources'])
            with patch.object(sys,'argv',base+['--arm','bucket32']),self.assertRaises(SystemExit):bucket.main()
            with patch.object(sys,'argv',base+['--arm','bucket64']),patch.object(bucket.guard,'run_guarded',side_effect=KeyboardInterrupt),self.assertRaises(SystemExit):bucket.main()
            argv=['bucket','worker',*base[2:],'--arm','bucket64']
            with patch.object(sys,'argv',argv),patch.object(bucket,'diagnostic',return_value={'qualified':False}):bucket.main()
            next_study=root/'cli/study.json';base=['bucket','run','--study',str(next_study),'--expected-sha',probe.sha(next_study),'--budget',str(budget),'--arm','bucket32']
            with patch.object(sys,'argv',base),patch.object(bucket.guard,'run_guarded',side_effect=RuntimeError),self.assertRaises(SystemExit):bucket.main()
            self.assertEqual(probe.read(root/'cli/bucket32-execution.json')['reason'],'admission-failure:RuntimeError')


if __name__=='__main__':unittest.main()
