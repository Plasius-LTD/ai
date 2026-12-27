"""Hermetic paired-probe contracts, never real model-quality evidence."""
import copy
import json
from pathlib import Path
import shutil
import tempfile
import types
import unittest
from unittest.mock import patch
import context_probe as probe
import context_profiles
import dataset
import domain
import protocol
import training
import factor_study as factor
import evaluate_checkpoint as evaluation
import shared_resource_guard as shared_guard
from test_training import Tokenizer
import test_evaluation as evaluation_tests


class ContextProbeTests(unittest.TestCase):
    def fixture(self, root):
        helper=evaluation_tests.EvaluationTests();self.addCleanup(helper.doCleanups)
        _,_,cp=helper.checkpoint(root)
        shutil.rmtree(root/'data');dataset.write_dataset(root/'data',64,60)
        original=training.proposed_config(root/'data',root/'base')
        cfg=factor.extended_training_config(original)
        pilot={'sourceDigest':protocol.digest(cfg['sourceFiles']),'dataDigest':protocol.digest(cfg['dataFiles']),'configDigest':protocol.digest(cfg),'baseFiles':{'public-stub':training.sha(root/'base/public-stub')},'resourceAdmissionId':'cpu-test-only','purpose':'public-semantic-factor-pilot'}
        audit={'trainingRows':64,'developmentRows':60,'maxTrainingTokens':1400,'maxDevelopmentTokens':1400,'truncated':0,'backbonePasses':0}
        for name,value in [('config',cfg),('admission',pilot),('completion',{'completedUpdates':3000,'plannedUpdates':3000,'checkpointWritten':True}),('token-audit',audit),('batch-plan',training.plan_batches(64,3000,4,17))]:
            (cp/(name+'.json')).write_text(json.dumps(value))
        meta={'version':training.VERSION,'variant':cfg['variant'],'completedUpdates':3000,'seed':17,'initialTrainableKeys':['w'],'sourceDigest':pilot['sourceDigest'],'dataDigest':pilot['dataDigest'],'configDigest':pilot['configDigest'],'baseFiles':pilot['baseFiles'],'modelSha256':training.sha(cp/'model.safetensors'),'tokenAuditDigest':training.sha(cp/'token-audit.json'),'batchPlanDigest':training.sha(cp/'batch-plan.json'),'optimizer':cfg['optimizer'],'groupedFields':[g['id'] for g in domain.groups()],'developmentEvaluated':False,'qualified':False}
        (cp/'checkpoint-metadata.json').write_text(json.dumps(meta))
        legacy={'version':factor.VERSION,'originalConfig':original,'originalAdmission':{'baseFiles':pilot['baseFiles']},'sources':factor.hash_sources(factor.source_paths()),'qualified':False}
        legacy_path=root/'legacy.json';legacy_path.write_text(json.dumps(legacy))
        baseline=root/'baseline';baseline.mkdir();ad=factor.development_admission(cfg,pilot['baseFiles'],cp,{'id':'cpu-baseline-not-authority'})
        (baseline/'admission.json').write_text(json.dumps(ad))
        records=[];rows=training.read_rows(root/'data/development.jsonl')
        summary=evaluation.evaluate_rows(rows,Tokenizer(),lambda packed:{'scores':list(range(len(packed['positions']))),'actualBackbonePythonForwards':1},records.append)
        (baseline/'raw.jsonl').write_text(''.join(protocol.canonical(r)+'\n' for r in records))
        summary.update(version=evaluation.VERSION,completeDevelopment=True,expectedDevelopmentRows=60,sourceIntegrityAfter=True,checkpointWeightsSha256=meta['modelSha256'],checkpointMetadataSha256=training.sha(cp/'checkpoint-metadata.json'),sourceDigest=ad['sourceDigest'],configDigest=ad['configDigest'],dataDigest=ad['dataDigest'],rawSha256=training.sha(baseline/'raw.jsonl'))
        (baseline/'summary.json').write_text(json.dumps(summary))
        roots={}
        for i,name in enumerate(context_profiles.PROFILE_IDS):
            dest=root/f'profile-{i}';context_profiles.write_dataset(root/'data',dest,name,training.sha(root/'data/manifest.json'));roots[name]=dest
        args=(legacy_path,training.sha(legacy_path),cp,baseline,Path(context_profiles.__file__),roots)
        study=probe.prepare(*args,root/'study')
        return study,args

    def window(self):
        import time
        now=time.time()*1000
        return {'id':'cpu-double-operator-budget','mode':'shared','authorizationRef':'CPU contract test with explicit fake runtime','startUtcMs':now-1000,'endUtcMs':now+60000}

    def test_preparation_binds_complete_baseline_and_profiles_without_resource_permission(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,args=self.fixture(root)
            self.assertEqual(s['rows'],60);self.assertFalse(s['qualified']);self.assertEqual(s['resourceAdmission'],'pending');self.assertEqual(s['resourceMode'],'shared')
            self.assertEqual(set(s['profiles']),set(context_profiles.PROFILE_IDS))
            self.assertIn(str(Path(probe.__file__).resolve()),s['sources'])
            probe.verify(s)
            with self.assertRaises(FileExistsError):probe.prepare(*args,root/'study')
            for value in [{'rows':6},{'qualified':True},{'version':'other'}]:
                with self.assertRaises((ValueError,RuntimeError)):probe.verify({**s,**value})

    def test_incomplete_or_rehashed_altered_baseline_is_rejected(self):
        for case in ['incomplete','raw','packet','gold','id','checkpoint','profile','sources']:
            with self.subTest(case=case),tempfile.TemporaryDirectory() as td:
                root=Path(td);s,_=self.fixture(root)
                if case=='checkpoint':(root/'checkpoint/model.safetensors').write_text('changed')
                elif case=='profile':(root/'profile-0/development.jsonl').write_text('changed')
                elif case=='sources':s['sources'].pop(next(iter(s['sources'])))
                else:
                    summary=json.loads((root/'baseline/summary.json').read_text())
                    if case=='incomplete':summary['completeDevelopment']=False
                    elif case=='raw':(root/'baseline/raw.jsonl').write_text('changed')
                    else:
                        rows=training.read_rows(root/'baseline/raw.jsonl')
                        if case=='packet':rows[0]['packet']['context']='changed'
                        elif case=='gold':rows[0]['goldIntent']['desired']=[]
                        else:rows[0]['id']='different'
                        (root/'baseline/raw.jsonl').write_text(''.join(protocol.canonical(r)+'\n' for r in rows));summary['rawSha256']=training.sha(root/'baseline/raw.jsonl')
                    (root/'baseline/summary.json').write_text(json.dumps(summary))
                with self.assertRaises((ValueError,RuntimeError)):probe.verify(s)

    def test_dependency_conflicts_and_unbound_legacy_stop_before_loading_runtime(self):
        import sys
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,_=self.fixture(root)
            with patch.dict(sys.modules,{'training':types.SimpleNamespace(__file__='/other/training.py')}):
                with self.assertRaises(RuntimeError):probe.verify(s)
            with self.assertRaises(ValueError):probe.prepare(root/'legacy.json','0'*64,root/'checkpoint',root/'baseline',Path(context_profiles.__file__),{},root/'no')
            self.assertFalse((root/'no').exists())
            original_sha=probe.sha
            def drift(path):
                return '0'*64 if Path(path).resolve()==Path(context_profiles.__file__).resolve() else original_sha(path)
            with patch.object(probe,'sha',side_effect=drift),patch.object(probe,'dependencies') as load:
                with self.assertRaises(RuntimeError):probe.verify(s)
                load.assert_not_called()

    def test_cli_requires_binding_and_preserves_guard_failure_and_existing_evidence(self):
        import sys
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,args=self.fixture(root);window=root/'budget.json';window.write_text(json.dumps(self.window()))
            study=root/'study/study.json'
            base=['probe','run','--study',str(study),'--budget',str(window),'--arm','control']
            with patch.object(sys,'argv',base),patch.object(probe,'resource_guard',return_value=shared_guard),patch.object(shared_guard,'run_guarded',return_value={'status':'stopped','reason':'run-budget-ended','qualified':False,'resourceMode':'shared'}) as guard:
                with self.assertRaises(SystemExit):probe.main()
                self.assertEqual(guard.call_args.args[2],s['sources'])
                self.assertIn('--expected-sha',guard.call_args.args[0])
            prior=(root/'study/control-execution.json').read_bytes()
            with patch.object(sys,'argv',base),patch.object(probe,'resource_guard',return_value=shared_guard),patch.object(shared_guard,'run_guarded') as guard:
                with self.assertRaises(SystemExit):probe.main()
                guard.assert_not_called()
            self.assertEqual((root/'study/control-execution.json').read_bytes(),prior)
            worker=['probe','worker','--study',str(study),'--budget',str(window),'--arm','control']
            with patch.object(sys,'argv',worker),patch.object(probe,'diagnostic') as diagnostic:
                with self.assertRaises(SystemExit):probe.main()
                diagnostic.assert_not_called()
            with patch.object(sys,'argv',worker+['--expected-sha',probe.sha(study)]),patch.object(probe,'diagnostic',return_value={'qualified':False}) as diagnostic:
                probe.main();diagnostic.assert_called_once()
            for argv in [['probe','prepare'],['probe','run']]:
                with patch.object(sys,'argv',argv),self.assertRaises(SystemExit):probe.main()
            out=root/'via-cli'
            argv=['probe','prepare','--legacy-study',str(args[0]),'--legacy-sha',args[1],'--checkpoint',str(args[2]),'--baseline',str(args[3]),'--profile-module',str(args[4]),'--authorization-dataset',str(args[5][probe.PROFILES[0]]),'--field-dataset',str(args[5][probe.PROFILES[1]]),'--destination',str(out)]
            with patch.object(sys,'argv',argv):probe.main()
            self.assertFalse(json.loads((out/'study.json').read_text())['qualified'])

    def test_three_arms_reuse_evaluator_preserve_every_row_and_close_fake_runtime(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,_=self.fixture(root);closed=[]
            def loader(*args):
                return types.SimpleNamespace(backend='cpu-contract-double',tokenizer=Tokenizer(),score=lambda packed,positions:{'scores':list(range(len(positions))),'actualBackbonePythonForwards':1},close=lambda:closed.append(True))
            for arm in probe.ARMS:
                result=probe.diagnostic(s,self.window(),arm,root/arm,loader=loader)
                self.assertEqual(result['rows'],60);self.assertEqual(result['actualBackbonePythonForwards'],60)
                self.assertFalse(result['qualified']);self.assertEqual(result['independentSamples'],0);self.assertEqual(result['backend'],'cpu-contract-double')
                raw=training.read_rows(root/arm/'raw.jsonl');self.assertEqual(len(raw),60)
                original=training.read_rows(root/'data/development.jsonl')
                for r,g in zip(raw,original):
                    expected=g['packet'] if arm=='control' else context_profiles.apply(g['packet'],arm)
                    self.assertEqual(r['packet'],expected);self.assertEqual(r['goldFields'],g['goldFields']);self.assertEqual(r['goldIntent'],g['goldIntent'])
                    self.assertEqual(r['computeAccounting']['processedTokens'],r['inputTokens'])
                with self.assertRaises(FileExistsError):probe.diagnostic(s,self.window(),arm,root/arm,loader=loader)
            self.assertEqual(len(closed),3)

    def test_bad_forwards_interruption_and_expired_windows_cannot_become_success(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,_=self.fixture(root);closed=[]
            runtime=types.SimpleNamespace(backend='cpu-contract-double',tokenizer=Tokenizer(),score=lambda p,pos:{'scores':list(range(len(pos))),'actualBackbonePythonForwards':2},close=lambda:closed.append(True))
            r=probe.diagnostic(s,self.window(),'control',root/'bad',loader=lambda *a:runtime)
            self.assertEqual(r['errorRows'],60);self.assertFalse(r['qualified'])
            self.assertTrue(all(x['computeAccounting']['processedTokens'] is None for x in training.read_rows(root/'bad/raw.jsonl')))
            def interrupt(*args):raise KeyboardInterrupt()
            runtime.score=interrupt
            with self.assertRaises(KeyboardInterrupt):probe.diagnostic(s,self.window(),'control',root/'partial',loader=lambda *a:runtime)
            self.assertEqual(len(closed),2);self.assertFalse(json.loads((root/'partial/completion.json').read_text())['summaryWritten'])
            w=self.window();w['endUtcMs']=w['startUtcMs']
            with self.assertRaises(ValueError):probe.diagnostic(s,w,'control',root/'expired',loader=lambda *a:runtime)
            with self.assertRaises(ValueError):probe.diagnostic(s,self.window(),'other',root/'other',loader=lambda *a:runtime)

    def test_data_drift_after_scoring_and_loader_failure_preserve_failure_and_cleanup(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,_=self.fixture(root);closed=[];calls=[]
            def score(packed,positions):
                if not calls:(root/'profile-0/development.jsonl').write_text('drift during execution')
                calls.append(True)
                return {'scores':list(range(len(positions))),'actualBackbonePythonForwards':1}
            runtime=types.SimpleNamespace(backend='cpu-contract-double',tokenizer=Tokenizer(),score=score,close=lambda:closed.append(True))
            with self.assertRaises(ValueError):probe.diagnostic(s,self.window(),'control',root/'drifted',loader=lambda *a:runtime)
            self.assertEqual(len(calls),60);self.assertEqual(closed,[True])
            result=json.loads((root/'drifted/completion.json').read_text())
            self.assertEqual(result['rowsWritten'],60);self.assertFalse(result['summaryWritten'])
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,_=self.fixture(root)
            def fail(*args):raise RuntimeError('explicit loader failure')
            with self.assertRaises(RuntimeError):probe.diagnostic(s,self.window(),'control',root/'load-failed',loader=fail)
            self.assertFalse(json.loads((root/'load-failed/completion.json').read_text())['summaryWritten'])


if __name__=='__main__':unittest.main()
