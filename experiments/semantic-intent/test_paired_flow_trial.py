"""Fresh disposable pair; no private probes or actual model work."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import context_probe as probe
import json
import copy
import sys
import runpy
import time
import language_trial as trial
import language_coverage as coverage
import paired_flow_trial as pair
import test_language_trial


class PairedFlowTrialTests(unittest.TestCase):
    def setup_pair(self, root):
        helper = test_language_trial.LanguageTrialTests()
        self.addCleanup(helper.doCleanups)
        _, args = helper.fixture(root)
        paths = []
        for variant in ('additive-binding', 'flow-language-contrast'):
            corpus = root / variant
            coverage.write_dataset(root/'data', corpus, probe.sha(root/'data/manifest.json'), variant=variant)
            dest = root / (variant + '-study')
            trial.prepare(*args[:3], corpus, dest)
            paths.append(dest/'study.json')
        return paths

    def call(self, paths):
        a,b = paths
        return pair.preflight(a, probe.sha(a), b, probe.sha(b))

    def test_actual_prepared_pair_is_read_only_and_bound(self):
        with TemporaryDirectory() as temp:
            paths = self.setup_pair(Path(temp))
            before = [p.read_bytes() for p in paths]
            with patch.object(trial.guard, 'run_guarded') as guard:
                report = self.call(paths)
                self.assertEqual(report, self.call(paths))
                guard.assert_not_called()
            self.assertEqual(before, [p.read_bytes() for p in paths])
            self.assertFalse(report['qualified'])
            self.assertEqual(report['modelCalls'], 0)
            self.assertEqual(report['trainingUpdatesExecuted'], 0)
            self.assertFalse(report['privateHoldoutRead'])
            self.assertEqual(report['plannedUpdatesPerArm'], 3000)
            self.assertEqual(sum(report['modeCounts'].values()), report['rowsPerArm'])
            self.assertEqual(set(report['changedDirectionCounts']), {'create','remove','inbound','outbound'})
            for flow,count in report['activeDirectionCounts'].items():
                self.assertEqual(report['changedDirectionCounts'][flow], (count+1)//2)
            with self.assertRaises(ValueError):
                pair.preflight(paths[0], '0'*64, paths[1], probe.sha(paths[1]))
            with self.assertRaises(ValueError):
                self.call(paths[::-1])
            with self.assertRaises(ValueError):
                self.call([paths[0],paths[0]])
            (paths[1].parent/'train-execution.json').touch()
            with self.assertRaisesRegex(ValueError, 'before any arm'):
                self.call(paths)

    def test_guarded_execution_binds_same_receipt_for_both_arms(self):
        with TemporaryDirectory() as temp:
            root=Path(temp); paths=self.setup_pair(root)
            receipt=root/'paired-receipt.json'; probe.write(receipt,self.call(paths))
            bindings={'receipt':str(receipt),'receiptSha':probe.sha(receipt),
                      'control':str(paths[0]),'controlSha':probe.sha(paths[0]),
                      'candidate':str(paths[1]),'candidateSha':probe.sha(paths[1])}
            now=time.time()*1000
            budget={'id':'paired-cpu-double','mode':'shared','authorizationRef':'no model',
                    'startUtcMs':now-1,'endUtcMs':now+60000}
            with patch.object(trial.guard,'run_guarded',return_value={'status':'finished'}) as run:
                with self.assertRaisesRegex(ValueError,'matched pair receipt'):
                    trial.execute(paths[1],probe.sha(paths[1]),'train',budget)
                with self.assertRaisesRegex(ValueError,'Complete sealed pair'):
                    trial.execute(paths[1],probe.sha(paths[1]),'train',budget,{})
                with self.assertRaisesRegex(ValueError,'member'):
                    trial.execute(paths[1],probe.sha(paths[1]),'train',budget,
                                  {**bindings,'candidate':str(paths[0])})
                with self.assertRaisesRegex(ValueError,'Exact sealed pair receipt'):
                    trial.execute(paths[1],probe.sha(paths[1]),'train',budget,
                                  {**bindings,'receiptSha':'0'*64})
                run.assert_not_called()
                # A self-rehashed but altered receipt is rejected against recomputation.
                original=receipt.read_bytes()
                bad=json.loads(original);bad['plannedUpdatesPerArm']=4500
                probe.write(receipt,bad)
                with self.assertRaisesRegex(ValueError,'receipt drift'):
                    trial.execute(paths[1],probe.sha(paths[1]),'train',budget,
                                  {**bindings,'receiptSha':probe.sha(receipt)})
                receipt.write_bytes(original)
                for path in paths:
                    result=trial.execute(path,probe.sha(path),'train',budget,bindings)
                    self.assertEqual(result['pairReceiptSha256'],bindings['receiptSha'])
                    self.assertEqual(probe.read(path.parent/'train-execution.json')['pairReceiptSha256'],
                                     bindings['receiptSha'])
                self.assertEqual(run.call_count,2)

    def test_cli_bindings_and_post_execution_pair_drift_are_retained(self):
        with TemporaryDirectory() as temp:
            root=Path(temp); paths=self.setup_pair(root)
            receipt=root/'receipt.json';probe.write(receipt,self.call(paths))
            bindings={'receipt':str(receipt),'receiptSha':probe.sha(receipt),
                      'control':str(paths[0]),'controlSha':probe.sha(paths[0]),
                      'candidate':str(paths[1]),'candidateSha':probe.sha(paths[1])}
            bindings_path=root/'pair.json';probe.write(bindings_path,bindings)
            now=time.time()*1000
            budget={'id':'paired-cpu-double','mode':'shared','authorizationRef':'no model',
                    'startUtcMs':now-1,'endUtcMs':now+60000}
            budget_path=root/'budget.json';probe.write(budget_path,budget)
            argv=['language_trial','train','--study',str(paths[1]),'--expected-sha',probe.sha(paths[1]),
                  '--budget',str(budget_path),'--paired-bindings',str(bindings_path)]
            with patch.object(sys,'argv',argv),patch.object(trial,'execute',return_value={'status':'finished'}) as execute:
                trial.main()
                execute.assert_called_once_with(str(paths[1]),probe.sha(paths[1]),'train',budget,paired=bindings)
            def corrupt(*args,**kwargs):
                receipt.write_text('changed-after-resource-work')
                return {'status':'finished'}
            with patch.object(trial.guard,'run_guarded',side_effect=corrupt):
                result=trial.execute(paths[1],probe.sha(paths[1]),'train',budget,bindings)
            self.assertEqual(result['status'],'failed')
            self.assertEqual(result['reason'],'phase-integrity-failure:ValueError')
            self.assertEqual(result['pairReceiptSha256'],bindings['receiptSha'])

    def test_independent_cross_arm_checks_after_each_arm_has_been_verified(self):
        # Fault injection after individual verification isolates the cross-arm audit's
        # own rejecting branches; the first tests exercise the unmodified verifier.
        with TemporaryDirectory() as temp:
            root=Path(temp); paths=self.setup_pair(root)
            a,b=map(trial.read,paths)
            f,coverage_module=trial.verify(a)
            corpora=[Path(x['corpus']) for x in (a,b)]
            original=[f.training.read_rows(x/'training.jsonl') for x in corpora]
            selected=next(i for i,(x,y) in enumerate(zip(*original)) if x!=y)
            untouched=next(i for i,(x,y) in enumerate(zip(*original)) if x==y)
            for label,index,alter,regex in [
                ('unselected',untouched,lambda r:r.update(id='changed'),'Unselected'),
                ('supervision',selected,lambda r:r.update(id='changed'),'row identity'),
                ('menu',selected,lambda r:r['packet'].update(groups=[]),'packet menu'),
                ('surface',selected,lambda r:r['packet'].update(requestId=original[0][selected]['packet']['requestId']),'request surface'),
            ]:
                rows=copy.deepcopy(original)
                alter(rows[1][index])
                with self.subTest(label=label),patch.object(trial,'verify',return_value=(f,coverage_module)),patch.object(f.training,'read_rows',side_effect=rows),self.assertRaisesRegex(ValueError,regex):
                    self.call(paths)
            for rows, regex in [
                ([original[0],original[1][:-1]],'row counts'),
                ([[],[]],'Every active'),
            ]:
                with patch.object(trial,'verify',return_value=(f,coverage_module)),patch.object(f.training,'read_rows',side_effect=rows),self.assertRaisesRegex(ValueError,regex):
                    self.call(paths)
            b['config']['seed']+=1
            probe.write(paths[1],b)
            with patch.object(trial,'verify',return_value=(f,coverage_module)),self.assertRaisesRegex(ValueError,'non-data'):
                self.call(paths)
            b['config']['seed']-=1
            probe.write(paths[1],b)
            manifest_path=corpora[1]/'manifest.json';manifest=probe.read(manifest_path)
            saved=manifest_path.read_bytes();manifest['sourceFiles']={}
            probe.write(manifest_path,manifest)
            with patch.object(trial,'verify',return_value=(f,coverage_module)),self.assertRaisesRegex(ValueError,'source inventory'):
                self.call(paths)
            manifest_path.write_bytes(saved)
            with patch.object(trial,'verify',return_value=(f,coverage_module)):
                (corpora[1]/'development.jsonl').write_text('different')
                with self.assertRaisesRegex(ValueError,'Development bytes'):
                    self.call(paths)

    def test_cli_receipt_and_final_integrity(self):
        with TemporaryDirectory() as temp:
            root=Path(temp); paths=self.setup_pair(root)
            a,b=paths
            argv=['paired','--control',str(a),'--control-sha',probe.sha(a),'--candidate',str(b),'--candidate-sha',probe.sha(b)]
            with patch.object(sys,'argv',argv),patch('builtins.print') as printed:
                runpy.run_module('paired_flow_trial',run_name='__main__')
                self.assertEqual(json.loads(printed.call_args.args[0]),self.call(paths))
            receipt=root/'receipt.json';probe.write(receipt,self.call(paths))
            saved=probe.sha(receipt);expected=[probe.sha(p) for p in paths];real=trial.sha
            def corrupt_after_receipt(path):
                if Path(path)==receipt and corrupt_after_receipt.seen:
                    return '0'*64
                if Path(path)==receipt:
                    corrupt_after_receipt.seen=True
                return real(path)
            corrupt_after_receipt.seen=False
            with patch.object(trial,'sha',side_effect=corrupt_after_receipt),self.assertRaisesRegex(ValueError,'receipt changed'):
                pair.verify_receipt(receipt,saved,a,expected[0],b,expected[1])
            def corrupt_after_arm(path):
                if Path(path).resolve()==a.resolve() and corrupt_after_arm.seen:
                    return '0'*64
                if Path(path).resolve()==a.resolve():
                    corrupt_after_arm.seen=True
                return real(path)
            corrupt_after_arm.seen=False
            with patch.object(trial,'sha',side_effect=corrupt_after_arm),self.assertRaisesRegex(ValueError,'study changed'):
                pair.preflight(a,expected[0],b,expected[1])

    def test_individually_valid_but_unmatched_schedule_is_rejected(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            paths = self.setup_pair(root)
            candidate = trial.read(paths[1])
            extra = root/'different-schedule'
            trial.prepare(candidate['legacyStudy'], candidate['legacySha256'], candidate['control'],
                          candidate['corpus'], extra, updates=4500)
            trial.verify(trial.read(extra/'study.json'))
            with self.assertRaisesRegex(ValueError, 'Matched model'):
                self.call([paths[0],extra/'study.json'])
            (Path(candidate['corpus'])/'training.jsonl').write_text('corrupt')
            with self.assertRaises((ValueError,RuntimeError)):
                self.call(paths)


if __name__ == '__main__':
    unittest.main()
