"""CPU contract tests; these doubles provide no model-quality evidence."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import language_trial as trial
import language_coverage as coverage
import context_probe as probe
import test_context_probe


class LanguageTrialTests(unittest.TestCase):
    def test_convergence_changes_only_explicit_schedule_and_rejects_undeclared_updates(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);baseline,args=self.fixture(root)
            extended=trial.prepare(*args,root/'extended',updates=6000)
            self.assertEqual(extended['trainingUpdates'],6000)
            self.assertEqual({**baseline['config'],'updates':6000},extended['config'])
            trial.verify(extended)
            with self.assertRaises((ValueError,RuntimeError)):trial.verify({**extended,'trainingUpdates':3000})
            with self.assertRaises(ValueError):trial.prepare(*args,root/'bad',updates=4000)

    def test_intermediate_horizon_is_explicit_preserves_defaults_and_rejects_plan_drift(self):
        import sys
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);baseline,args=self.fixture(root)
            intermediate=trial.prepare(*args,root/'intermediate',updates=4500)
            self.assertEqual(baseline['trainingUpdates'],3000)
            self.assertEqual(intermediate['trainingUpdates'],4500)
            self.assertEqual({**baseline['config'],'updates':4500},intermediate['config'])
            trial.verify(intermediate)
            with self.assertRaises(RuntimeError):trial.verify({**intermediate,'trainingUpdates':6000})
            for count in [True,None,4000,4500.0]:
                with self.assertRaises(ValueError):trial.prepare(*args,root/'bad-intermediate',updates=count)
            argv=['trial','prepare','--updates','4500','--legacy-study',str(args[0]),'--legacy-sha',args[1],'--control',str(args[2]),'--corpus',str(args[3]),'--destination',str(root/'cli-intermediate')]
            with patch.object(sys,'argv',argv):trial.main()
            self.assertEqual(probe.read(root/'cli-intermediate/study.json')['trainingUpdates'],4500)

    def test_declared_rate_is_isolated_default_unchanged_and_drift_rejected(self):
        import sys
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);baseline,args=self.fixture(root);original=copy.deepcopy(baseline)
            self.assertNotIn('learningRate',baseline)
            faster=trial.prepare(*args,root/'faster',learning_rate=.0002)
            self.assertEqual(faster['learningRate'],.0002)
            self.assertEqual(faster['config'],{**baseline['config'],'optimizer':{**baseline['config']['optimizer'],'learningRate':.0002}})
            f,_=trial.verify(faster)
            self.assertEqual(f.training.OPTIMIZER['learningRate'],.0001)
            self.assertEqual(baseline,original)
            same=trial.prepare(*args,root/'explicit-original',learning_rate=.0001)
            self.assertEqual(same['config'],baseline['config'])
            with self.assertRaises(RuntimeError):trial.verify({**faster,'learningRate':.0001})
            for rate in [True,0,-.0002,.0003,float('nan'),float('inf'),'.0002']:
                with self.assertRaises(ValueError):trial.prepare(*args,root/'bad-rate',learning_rate=rate)
            argv=['trial','prepare','--learning-rate','0.0002','--legacy-study',str(args[0]),'--legacy-sha',args[1],'--control',str(args[2]),'--corpus',str(args[3]),'--destination',str(root/'cli-rate')]
            with patch.object(sys,'argv',argv):trial.main()
            self.assertEqual(probe.read(root/'cli-rate/study.json')['learningRate'],.0002)
            with patch.object(sys,'argv',['trial','train','--learning-rate','0.0002']),self.assertRaises(SystemExit):trial.main()

    def test_direct_padded_evaluation_retains_all_rows_and_closes_runtime(self):
        from test_training import Tokenizer
        import types
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,_=self.fixture(root);f,_=trial.verify(s);closed=[]
            runtime=types.SimpleNamespace(tokenizer=Tokenizer(),backend='CPU-double',close=lambda:closed.append(True))
            def score(packed,positions):
                self.assertEqual(len(packed['tokens'])%32,0)
                return {'scores':list(range(len(positions))),'actualBackbonePythonForwards':1}
            runtime.score=score
            with patch.object(trial,'checkpoint_admission',return_value=({},{})):
                result=trial.evaluate_padded(s,self.budget('evaluate-padded'),root/'padded',loader=lambda *_:runtime)
            self.assertEqual(result['rows'],60);self.assertFalse(result['qualified']);self.assertEqual(closed,[True])
            rows=f.training.read_rows(root/'padded/raw.jsonl')
            self.assertEqual(len(rows),60)
            self.assertTrue(all(r['computeAccounting']['processedTokens']%32==0 for r in rows))
            with self.assertRaises(FileNotFoundError):trial.checkpoint_admission(s,f,root/'absent',self.budget('evaluate-padded'))

    def test_conflicting_cached_authorship_module_is_rejected(self):
        import sys
        import types
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,_=self.fixture(root)
            for name in ['language_coverage','retained_coverage','binding_curriculum','context_profiles']:
                with self.subTest(name=name),patch.dict(sys.modules,{name:types.SimpleNamespace(__file__='/different/'+name+'.py')}):
                    with self.assertRaises(RuntimeError):trial.verify(s)

    def fixture(self, root):
        helper=test_context_probe.ContextProbeTests();self.addCleanup(helper.doCleanups)
        old,args=helper.fixture(root)
        coverage.write_dataset(root/'data',root/'coverage',probe.sha(root/'data/manifest.json'))
        params=(args[0],args[1],args[2],root/'coverage')
        return trial.prepare(*params,root/'trial'),params

    def budget(self, phase):
        import time
        now=time.time()*1000
        return {'id':'cpu-contract-budget','mode':'shared','authorizationRef':'CPU test double, no model','startUtcMs':now-1,'endUtcMs':now+trial.LIMITS[phase]-1}

    def test_fixed_plan_and_complete_sources_before_import(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,args=self.fixture(root)
            f,_=trial.verify(s)
            expected=f.extended_training_config(probe.read(args[0])['originalConfig'])
            self.assertEqual({k:v for k,v in s['config'].items() if k not in trial.DATA_KEYS},{k:v for k,v in expected.items() if k not in trial.DATA_KEYS})
            self.assertEqual(s['config']['updates'],3000);self.assertFalse(s['qualified'])
            self.assertEqual(s['resourceMode'],'shared')
            self.assertIn(str(Path(trial.__file__).resolve()),s['sources'])
            self.assertIn(str(Path(coverage.__file__).resolve()),s['sources'])
            with self.assertRaises(FileExistsError):trial.prepare(*args,root/'trial')
            for key in ['sources','config','corpusManifestSha256','controlWeightsSha256','qualified']:
                bad=copy.deepcopy(s)
                if key=='sources':bad[key].pop(next(iter(bad[key])))
                elif key=='config':bad[key]['updates']=200
                else:bad[key]='changed'
                with self.subTest(key=key),self.assertRaises((ValueError,RuntimeError)):trial.verify(bad)
            with patch.object(trial,'sha',return_value='0'*64),patch.object(probe,'dependencies') as load:
                with self.assertRaises(RuntimeError):trial.verify(s)
                load.assert_not_called()

    def test_commands_admissions_and_shared_phase_caps(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,_=self.fixture(root);path=root/'trial/study.json'
            def complete(command,*args,**kwargs):
                self.assertEqual(kwargs['budget_limit_ms'],4500000)
                self.assertTrue(command[1].endswith('/training.py'))
                self.assertNotIn('--checkpoint',command)
                config=probe.read(command[command.index('--config')+1])
                ad=probe.read(command[command.index('--admission')+1])
                self.assertEqual(config,s['config']);self.assertEqual(ad['baseFiles'],s['baseFiles'])
                return {'status':'finished','exitCode':0,'sourceIntegrityAfter':True,'qualified':False}
            with patch.object(trial.guard,'run_guarded',side_effect=complete):
                r=trial.execute(path,probe.sha(path),'train',self.budget('train'))
            self.assertEqual(r['status'],'finished')
            prior=(root/'trial/train-execution.json').read_bytes()
            with self.assertRaises(FileExistsError):trial.execute(path,probe.sha(path),'train',self.budget('train'))
            self.assertEqual(prior,(root/'trial/train-execution.json').read_bytes())
            with self.assertRaises((FileNotFoundError,RuntimeError)):trial.execute(path,probe.sha(path),'evaluate',self.budget('evaluate'))
            self.assertFalse((root/'trial/evaluate-execution.json').exists())

    def test_checkpoint_validation_and_failures_preserve_evidence(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,_=self.fixture(root);path=root/'trial/study.json'
            with self.assertRaises(ValueError):trial.execute(path,'0'*64,'train',self.budget('train'))
            with self.assertRaises(ValueError):trial.execute(path,probe.sha(path),'other',self.budget('train'))
            for phase in ['evaluate','train']:
                f,_=trial.verify(s)
                ad=f.development_admission
                def admit(cfg,base,cp,budget):
                    return {'purpose':'cpu-double'} if Path(cp).resolve()==(root/'trial/train').resolve() else ad(cfg,base,cp,budget)
                with patch.object(f.evaluation,'verify',return_value={}),patch.object(f,'development_admission',side_effect=admit),patch.object(trial.guard,'run_guarded',side_effect=KeyboardInterrupt):
                    result=trial.execute(path,probe.sha(path),phase,self.budget(phase))
                self.assertEqual(result['reason'],'operator-interrupted')
                self.assertTrue((root/f'trial/{phase}-execution.json').exists())

    def test_cli_bindings_and_integrity_failure(self):
        import sys
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,args=self.fixture(root);path=root/'trial/study.json'
            for argv in [['trial','prepare'],['trial','train']]:
                with patch.object(sys,'argv',argv),self.assertRaises(SystemExit):trial.main()
            argv=['trial','prepare','--legacy-study',str(args[0]),'--legacy-sha',args[1],'--control',str(args[2]),'--corpus',str(args[3]),'--destination',str(root/'cli')]
            with patch.object(sys,'argv',argv):trial.main()
            budget=root/'budget.json';probe.write(budget,self.budget('train'))
            argv=['trial','train','--study',str(path),'--expected-sha',probe.sha(path),'--budget',str(budget)]
            with patch.object(sys,'argv',argv),patch.object(trial,'execute',return_value={'status':'finished'}):trial.main()
            with patch.object(sys,'argv',argv),patch.object(trial,'execute',return_value={'status':'failed'}),self.assertRaises(SystemExit):trial.main()
            with patch.object(trial.guard,'run_guarded',side_effect=RuntimeError('CPU failure')):
                result=trial.execute(path,probe.sha(path),'train',self.budget('train'))
            self.assertEqual(result['reason'],'phase-integrity-failure:RuntimeError')
            with self.assertRaises(ValueError):trial.prepare(*args,root/'data/nested')
            (root/'coverage/training.jsonl').write_text('corrupt')
            with self.assertRaises(ValueError):trial.verify(s)


if __name__=='__main__':unittest.main()
