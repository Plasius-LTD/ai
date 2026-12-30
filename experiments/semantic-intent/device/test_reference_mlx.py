"""Native reference admission and accounting with synthetic backend only."""
import unittest,tempfile,json,hashlib
from pathlib import Path
from unittest.mock import patch
import reference_mlx as r
class ReferenceTests(unittest.TestCase):
 def fixture(self,t):
  root=Path(t);base=root/'base';base.mkdir();(base/'config.json').write_text('{}');(base/'model.safetensors').write_bytes(b'base');checkpoint=root/'checkpoint';checkpoint.mkdir();(checkpoint/'model.safetensors').write_bytes(b'weights');(checkpoint/'checkpoint-metadata.json').write_text('{"initialTrainableKeys":["w"]}');factory=root/'factory.py';factory.write_bytes(b'factory');data=root/'rows.jsonl'
  packet={'version':'semantic-factors.v1','requestId':'one','context':json.dumps({'originalRequest':'hello'}),'groups':[{'id':'mode','choices':['act','wait']}],'maxTokens':4096,'budgetMs':250};data.write_text(json.dumps({'id':'one','text':'hello','packet':packet,'goldFields':{'mode':'act'},'referenceScores':[2.,1.]})+'\n')
  self.enterContext(patch.object(r,'head',return_value='f'*40));self.enterContext(patch.object(r,'versions',return_value=r.VERSIONS));self.enterContext(patch.object(r,'FACTORY_SHA',r.sha(factory)));self.enterContext(patch.object(r.q,'validate_config'))
  for name in ['tokenizer.json','tokenizer_config.json']:(base/name).write_text('{}')
  orig=r.q.digest
  self.enterContext(patch.object(r.q,'digest',side_effect=lambda p:r.q.BASE_SHA if Path(p)==base/'model.safetensors'else r.q.CHECKPOINT_SHA if Path(p)==checkpoint/'model.safetensors'else {'tokenizer.json':'a8506e7111b80c6d8635951a02eab0f4e1a8e4e5772da83846579e97b16f61bf','tokenizer_config.json':'f7c61e32b7a17d19bf8e7037dcb74079a833e53ea9801f24008cac68458f03b7'}.get(Path(p).name,orig(p))))
  admission={'padding':'none','actorFlags':r.FLAGS,'sourceHead':r.head(),'sourceFiles':r.sources(),'dataSha256':r.sha(data),'runtime':r.VERSIONS,'ciChecks':{'build':'success','integrity':'success','coverage':'success'},'mode':'offline-reference','resourceAdmissionId':'shared-test','confidenceThreshold':.9,'deadlineMs':250,'scoreTolerance':1e-4}
  return base,checkpoint,factory,data,admission,root/'out'
 def test_guard_rejects_before_backend(self):
  for key,value in [('sourceHead','bad'),('sourceFiles',{}),('dataSha256','0'*64),('runtime',{}),('ciChecks',{'build':'pending'}),('mode','gameplay'),('resourceAdmissionId',''),('confidenceThreshold',.89),('deadlineMs',251),('scoreTolerance',.01)]:
   with self.subTest(key=key),tempfile.TemporaryDirectory()as t:
    b,c,f,d,a,o=self.fixture(t);a[key]=value
    with self.assertRaises(ValueError),patch.object(r,'load_native')as load:r.run(b,c,f,d,a,o)
    load.assert_not_called();self.assertFalse(o.exists())
 def test_changed_input_or_factory_refused(self):
  for changed in ['factory','data','packet','gold']:
   with self.subTest(changed=changed),tempfile.TemporaryDirectory()as t:
    b,c,f,d,a,o=self.fixture(t)
    if changed=='factory':f.write_bytes(b'changed')
    elif changed=='data':d.write_bytes(b'changed')
    else:
     row=json.loads(d.read_text());row['packet']['budgetMs']=251 if changed=='packet' else 250
     if changed=='gold':row['goldFields']={'mode':'unknown'}
     d.write_text(json.dumps(row)+'\n');a['dataSha256']=r.sha(d)
    with self.assertRaises((ValueError,RuntimeError)),patch.object(r,'load_native')as load:r.run(b,c,f,d,a,o)
    load.assert_not_called()
 def test_one_forward_raw_results_and_cleanup(self):
  with tempfile.TemporaryDirectory()as t:
   b,c,f,d,a,o=self.fixture(t);calls=[]
   class Backend:
    class tokenizer:
     @staticmethod
     def encode(text,**kw):return [1]
    def score(self,packed,positions):calls.append(packed);return {'scores':[2.,1.],'actualBackbonePythonForwards':1}
    def close(self):calls.append('closed')
   with patch.object(r,'load_native',return_value=Backend()):summary=r.run(b,c,f,d,a,o)
   self.assertEqual(summary['exact'],1);self.assertEqual(summary['forwards'],1);self.assertEqual(calls[-1],'closed');self.assertFalse(summary['qualified']);self.assertTrue(summary['sourceIntegrityAfter']);self.assertIsNone(json.loads((o/'raw.jsonl').read_text())['confidence'])
 def test_wrong_count_is_retained_failure(self):
  with tempfile.TemporaryDirectory()as t:
   b,c,f,d,a,o=self.fixture(t)
   class Backend:
    class tokenizer:
     @staticmethod
     def encode(text,**kw):return [1]
    def score(self,*args):return {'scores':[2.,1.],'actualBackbonePythonForwards':2}
    def close(self):pass
   with patch.object(r,'load_native',return_value=Backend()):s=r.run(b,c,f,d,a,o)
   self.assertEqual(s['failed'],1);self.assertEqual(s['exact'],0);self.assertEqual(json.loads((o/'raw.jsonl').read_text())['execution'],'failed')
 def test_native_loader_reuses_original_validated_loader_and_profile(self):
  with tempfile.TemporaryDirectory()as t:
   b,c,f,d,a,o=self.fixture(t)
   class Backend:tokenizer=object()
   with patch.object(r.factor,'load_runtime',return_value=Backend())as load,patch.object(r.roles,'TokenizerView',return_value='profiled'):
    self.assertEqual(r.load_native(b,c,f,a).tokenizer,'profiled');self.assertEqual(load.call_args.kwargs['factory'],f)

 def test_bad_model_or_tokenizer_identity_refused(self):
  with tempfile.TemporaryDirectory()as t:
   b,c,f,d,a,o=self.fixture(t)
   with patch.object(r.q,'digest',return_value='bad'),self.assertRaises(ValueError),patch.object(r,'load_native')as load:r.run(b,c,f,d,a,o)
   load.assert_not_called()
 def test_setup_failure_is_retained(self):
  with tempfile.TemporaryDirectory()as t:
   b,c,f,d,a,o=self.fixture(t)
   with patch.object(r,'load_native',side_effect=RuntimeError('private')),self.assertRaises(RuntimeError):r.run(b,c,f,d,a,o)
   self.assertEqual(json.loads((o/'setup-failure.json').read_text()),{'failureCode':'RuntimeError','qualified':False,'confidence':None})
 def test_profile_failure_releases_loaded_model(self):
  with tempfile.TemporaryDirectory()as t:
   b,c,f,d,a,o=self.fixture(t)
   from unittest.mock import Mock
   backend=Mock();backend.tokenizer=object()
   with patch.object(r.factor,'load_runtime',return_value=backend),patch.object(r.roles,'TokenizerView',side_effect=ValueError()),self.assertRaises(ValueError):r.load_native(b,c,f,a)
   backend.close.assert_called_once()
 def test_pre_forward_deadline_remains_zero_forward_failure(self):
  with tempfile.TemporaryDirectory()as t:
   b,c,f,d,a,o=self.fixture(t)
   from unittest.mock import Mock
   backend=Mock()
   with patch.object(r,'load_native',return_value=backend),patch.object(r.protocol,'score',return_value={'backbonePasses':0,'timedOut':True,'elapsedMs':251}):s=r.run(b,c,f,d,a,o)
   self.assertEqual(s['forwards'],0);self.assertEqual(s['late'],1);self.assertEqual(s['exact'],0);self.assertEqual(json.loads((o/'raw.jsonl').read_text())['execution'],'not-run')

 def test_dependency_and_flag_mismatch_refused_before_backend(self):
  for mode in ['foreign','flags','integer-flags']:
   with tempfile.TemporaryDirectory()as t:
    b,c,f,d,a,o=self.fixture(t)
    if mode=='flags':a['actorFlags']={}
    if mode=='integer-flags':a['actorFlags']={k:0 for k in r.FLAGS}
    with patch.object(r.factor,'__file__','/tmp/foreign.py' if mode=='foreign' else r.factor.__file__),self.assertRaises(ValueError),patch.object(r,'load_native')as load:r.run(b,c,f,d,a,o)
    load.assert_not_called()
 def test_source_and_metadata_helpers_are_forward_free(self):
  self.assertEqual(len(r.head()),40)
  with patch.object(r.importlib.metadata,'version',side_effect=lambda k:r.VERSIONS[k]):self.assertEqual(r.versions(),r.VERSIONS)

 def test_declared_padding_reuses_original_helper_and_positions(self):
  with tempfile.TemporaryDirectory()as t:
   b,c,f,d,a,o=self.fixture(t);a['padding']='bucket32';seen=[]
   class Backend:
    class tokenizer:
     @staticmethod
     def encode(text,**kw):return [1]
    def score(self,packed,positions):seen.append((len(packed['tokens']),positions));return {'scores':[2.,1.],'actualBackbonePythonForwards':1}
    def close(self):pass
   with patch.object(r,'load_native',return_value=Backend()):s=r.run(b,c,f,d,a,o)
   self.assertEqual(s['exact'],1);self.assertEqual(seen,[(32,[1,2])]);self.assertEqual(json.loads((o/'raw.jsonl').read_text())['processedTokens'],32)

 def test_empty_duplicate_rows_and_tokenizer_drift_refused(self):
  for mode in ['empty','duplicate','tokenizer']:
   with tempfile.TemporaryDirectory()as t:
    b,c,f,d,a,o=self.fixture(t)
    if mode=='empty':d.write_text('')
    elif mode=='duplicate':d.write_text(d.read_text()*2)
    a['dataSha256']=r.sha(d)
    digest=r.q.digest
    with patch.object(r.q,'digest',side_effect=lambda p:'bad'if mode=='tokenizer'and Path(p).name=='tokenizer.json'else digest(p)),self.assertRaises(ValueError),patch.object(r,'load_native')as load:r.run(b,c,f,d,a,o)
    load.assert_not_called()
 def test_no_reference_scores_and_request_mismatch(self):
  with tempfile.TemporaryDirectory()as t:
   b,c,f,d,a,o=self.fixture(t);row=json.loads(d.read_text());del row['referenceScores'];d.write_text(json.dumps(row)+'\n');a['dataSha256']=r.sha(d)
   self.assertEqual(len(r.verify(b,c,f,d,a)),1)
   row['text']='different';d.write_text(json.dumps(row)+'\n');a['dataSha256']=r.sha(d)
   with self.assertRaises(ValueError):r.verify(b,c,f,d,a)
