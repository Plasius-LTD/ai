"""CPU contracts only; never evidence of semantic model quality."""
import copy
from pathlib import Path
import shutil
import tempfile
import types
import unittest
from unittest.mock import patch
import binding_scope_probe as scope
import bucket_probe as bucket
import context_probe as probe
import test_bucket_probe
from test_training import Tokenizer
import training


class BindingScopeTests(unittest.TestCase):
    def fixture(self,root):
        helper=test_bucket_probe.BucketProbeTests();self.addCleanup(helper.doCleanups)
        _,args=helper.fixture(root)
        shutil.copytree(root/'trial/evaluate',root/'trial/evaluate-padded')
        summary=probe.read(root/'trial/evaluate-padded/summary.json')
        for key in ['version','sourceDigest','configDigest','dataDigest','checkpointMetadataSha256']:summary.pop(key)
        probe.write(root/'trial/evaluate-padded/summary.json',summary)
        return scope.prepare(*args,root/'scope'),args

    def budget(self):return test_bucket_probe.BucketProbeTests().budget()

    def test_static_contract_preserves_complete_original_and_all_other_fields(self):
        import dataset
        packet=dataset.rows('development',60)[0]['packet']
        before=copy.deepcopy(packet)
        for arm in scope.PROFILES:
            output=scope.transform(packet,arm)
            self.assertTrue(output['context'].endswith(packet['context']))
            self.assertEqual(output['context'],scope.CONTRACTS[arm]+packet['context'])
            self.assertEqual({k:v for k,v in output.items() if k not in ['context','requestId']},{k:v for k,v in packet.items() if k not in ['context','requestId']})
            self.assertEqual(output,scope.transform(packet,arm))
            self.assertNotEqual(output['requestId'],packet['requestId'])
            changed={**packet,'context':'Different request without any resource names.'}
            self.assertEqual(scope.transform(changed,arm)['context'],scope.CONTRACTS[arm]+changed['context'])
        self.assertEqual(packet,before)
        with self.assertRaises(ValueError):scope.transform(packet,'other')

    def test_full_control_closure_identity_before_import_and_immutability(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,args=self.fixture(root);scope.verify(s)
            self.assertEqual(s['rows'],60);self.assertEqual(s['profiles'],scope.PROFILES)
            self.assertIn(str(Path(scope.__file__).resolve()),s['sources'])
            with self.assertRaises(FileExistsError):scope.prepare(*args,root/'scope')
            with self.assertRaises(ValueError):scope.prepare(*args,root/'trial/new')
            for edit in [{'qualified':True},{'profiles':{}},{'rows':6},{'contracts':{}},{'sources':{}}]:
                with self.assertRaises((ValueError,RuntimeError)):scope.verify({**s,**edit})
            with patch.object(scope,'sha',return_value='0'*64),patch.object(bucket,'dependencies') as load:
                with self.assertRaises(RuntimeError):scope.verify(s)
                load.assert_not_called()
            raw=root/'trial/evaluate-padded/raw.jsonl';raw.write_text(raw.read_text()+'\n')
            with self.assertRaises((ValueError,RuntimeError)):scope.verify(s)

    def test_all_rows_scored_once_raw_original_preserved_and_cleanup(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,_=self.fixture(root);closed=[];calls=[]
            def score(packed,positions):
                calls.append(len(packed['tokens']))
                self.assertEqual(len(packed['tokens'])%32,0)
                return {'scores':list(range(len(positions))),'actualBackbonePythonForwards':1}
            runtime=types.SimpleNamespace(tokenizer=Tokenizer(),backend='CPU-only-double',score=score,close=lambda:closed.append(True))
            result=scope.diagnostic(s,'combined',self.budget(),root/'run',loader=lambda *_:runtime)
            rows=training.read_rows(root/'run/raw.jsonl');original=training.read_rows(Path(s['config']['dataRoot'])/'development.jsonl')
            self.assertEqual(len(calls),60);self.assertEqual(result['rows'],60);self.assertFalse(result['qualified']);self.assertEqual(closed,[True])
            for a,b in zip(rows,original):
                self.assertEqual(a['originalPacket'],b['packet']);self.assertEqual(a['packet'],scope.transform(b['packet'],'combined'))
                for key in ['id','goldFields','goldIntent']:self.assertEqual(a[key],b[key])
                self.assertEqual(a['actualBackbonePythonForwards'],1)
                self.assertEqual(a['computeAccounting']['encodedTokens'],a['inputTokens'])
            with self.assertRaises(RuntimeError):scope.diagnostic(s,'identity',self.budget(),root/'failed',loader=lambda *_:(_ for _ in ()).throw(RuntimeError('CPU fail')))
            self.assertFalse(probe.read(root/'failed/completion.json')['summaryWritten'])

    def test_score_failure_and_post_run_drift_are_never_hidden(self):
        for case in ['forward','drift']:
            with self.subTest(case=case),tempfile.TemporaryDirectory() as td:
                root=Path(td);s,_=self.fixture(root);f,*_=scope.verify(s);closed=[]
                def score(packed,positions):
                    if case=='forward':raise f.evaluation.ForwardFailure('CPU fail',0)
                    (root/'trial/train/model.safetensors').write_text('drift')
                    return {'scores':list(range(len(positions))),'actualBackbonePythonForwards':1}
                runtime=types.SimpleNamespace(tokenizer=Tokenizer(),backend='CPU-double',score=score,close=lambda:closed.append(True))
                if case=='forward':
                    result=scope.diagnostic(s,'target',self.budget(),root/'failed',loader=lambda *_:runtime)
                    self.assertEqual(result['errorRows'],60)
                else:
                    with self.assertRaises(RuntimeError):scope.diagnostic(s,'target',self.budget(),root/'failed',loader=lambda *_:runtime)
                self.assertEqual(closed,[True]);self.assertEqual(len(training.read_rows(root/'failed/raw.jsonl')),60)

    def test_control_schema_and_gold_repair_rejected_even_if_rehashed(self):
        for key in ['rows','sourceIntegrityAfter','qualified','packet']:
            with self.subTest(key=key),tempfile.TemporaryDirectory() as td:
                root=Path(td);s,args=self.fixture(root);control=root/'trial/evaluate-padded'
                if key=='packet':
                    import protocol
                    records=training.read_rows(control/'raw.jsonl');records[0]['packet']['context']='repair'
                    (control/'raw.jsonl').write_text(''.join(protocol.canonical(r)+'\n' for r in records))
                    summary=probe.read(control/'summary.json');summary['rawSha256']=probe.sha(control/'raw.jsonl')
                else:
                    summary=probe.read(control/'summary.json');summary[key]={'rows':1,'sourceIntegrityAfter':False,'qualified':True}[key]
                probe.write(control/'summary.json',summary)
                with self.assertRaises(ValueError):scope.prepare(*args,root/'another')

    def test_cli_bindings_workers_guard_receipts_and_no_overwrite(self):
        import sys
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,args=self.fixture(root);study=root/'scope/study.json';budget=root/'budget.json';probe.write(budget,self.budget())
            for argv in [['scope','prepare'],['scope','run']]:
                with patch.object(sys,'argv',argv),self.assertRaises(SystemExit):scope.main()
            with patch.object(sys,'argv',['scope','prepare','--g-study',str(args[0]),'--g-sha',args[1],'--destination',str(root/'cli')]):scope.main()
            base=['scope','run','--study',str(study),'--expected-sha',probe.sha(study),'--budget',str(budget)]
            def finish(*args,**kwargs):
                kwargs['observe']({'otherCandidateCount':1});return {'status':'finished','qualified':False}
            with patch.object(sys,'argv',base+['--arm','identity']),patch.object(scope.guard,'run_guarded',side_effect=finish):scope.main()
            with patch.object(sys,'argv',base+['--arm','identity']),self.assertRaises(SystemExit):scope.main()
            for arm,error in [('target',KeyboardInterrupt),('combined',RuntimeError)]:
                with patch.object(sys,'argv',base+['--arm',arm]),patch.object(scope.guard,'run_guarded',side_effect=error),self.assertRaises(SystemExit):scope.main()
            with patch.object(sys,'argv',['scope','worker',*base[2:],'--arm','target']),patch.object(scope,'diagnostic',return_value={'qualified':False}):scope.main()


if __name__=='__main__':unittest.main()
