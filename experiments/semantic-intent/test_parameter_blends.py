"""CPU-only interpolation contracts, not model-quality evidence."""
import copy
import json
from pathlib import Path
import shutil
import tempfile
import types
import unittest
from unittest.mock import patch
import parameter_blends as blends
import context_probe as probe
import test_language_trial
import training
import protocol
from test_training import Tokenizer


class Tensor:
    def __init__(self,values,dtype='f16'):self.values=values;self.shape=(len(values),);self.dtype=dtype


class ParameterBlendTests(unittest.TestCase):
    def fixture(self,root):
        helper=test_language_trial.LanguageTrialTests();self.addCleanup(helper.doCleanups)
        fs,args=helper.fixture(root)
        checkpoint=root/'trial/train';shutil.copytree(args[2],checkpoint)
        cfg=fs['config'];ad={'purpose':'public-semantic-factor-pilot','resourceAdmissionId':'cpu-only','sourceDigest':protocol.digest(cfg['sourceFiles']),'configDigest':protocol.digest(cfg),'dataDigest':protocol.digest(cfg['dataFiles']),'baseFiles':fs['baseFiles']}
        meta=probe.read(checkpoint/'checkpoint-metadata.json')
        meta.update(sourceDigest=ad['sourceDigest'],configDigest=ad['configDigest'],dataDigest=ad['dataDigest'])
        (checkpoint/'model.safetensors').write_text('new-cpu-stub-weights')
        meta['modelSha256']=probe.sha(checkpoint/'model.safetensors')
        for name,value in [('config',cfg),('admission',ad),('checkpoint-metadata',meta)]:probe.write(checkpoint/(name+'.json'),value)
        params=(args[0],args[1],root/'trial/study.json',probe.sha(root/'trial/study.json'))
        return blends.prepare(*params,root/'blend'),params

    def test_fixed_profiles_complete_source_and_component_configuration_binding(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,args=self.fixture(root)
            self.assertEqual(s['profiles'],{'b75-f25':.25,'b50-f50':.5,'b25-f75':.75})
            self.assertFalse(s['qualified']);self.assertEqual(s['rows'],60)
            self.assertEqual(len(s['components']),2);blends.verify(s)
            self.assertIn(str(Path(blends.__file__).resolve()),s['sources'])
            with self.assertRaises(FileExistsError):blends.prepare(*args,root/'blend')
            for edit in [{'rows':6},{'qualified':True},{'profiles':{'selected':.9}},{'sources':{}}]:
                with self.subTest(edit=edit),self.assertRaises((ValueError,RuntimeError)):blends.verify({**s,**edit})
            original_sha=blends.sha
            def drift(path):return '0'*64 if Path(path).resolve()==Path(blends.__file__).resolve() else original_sha(path)
            with patch.object(blends,'sha',side_effect=drift),patch.object(probe,'dependencies') as loader:
                with self.assertRaises(RuntimeError):blends.verify(s)
                loader.assert_not_called()

    def test_component_weight_and_training_config_drift_are_rejected(self):
        for case in ['weight','config','development']:
            with self.subTest(case=case),tempfile.TemporaryDirectory() as td:
                root=Path(td);s,_=self.fixture(root)
                if case=='weight':(root/'trial/train/model.safetensors').write_text('drift')
                elif case=='config':
                    cfg=probe.read(root/'trial/train/config.json');cfg['seed']=18;probe.write(root/'trial/train/config.json',cfg)
                else:(root/'coverage/development.jsonl').write_text('drift')
                with self.assertRaises((ValueError,RuntimeError)):blends.verify(s)

    def test_interpolation_endpoints_shape_dtype_finite_and_arithmetic(self):
        left={'w':Tensor([0.,4.])};right={'w':Tensor([4.,0.])}
        finite=lambda x:all(__import__('math').isfinite(v) for v in x.values)
        mix=lambda a,b,t:Tensor([(1-t)*x+t*y for x,y in zip(a.values,b.values)],a.dtype)
        self.assertIs(blends.interpolate(left,right,0,finite,mix)['w'],left['w'])
        self.assertIs(blends.interpolate(left,right,1,finite,mix)['w'],right['w'])
        self.assertEqual(blends.interpolate(left,right,.25,finite,mix)['w'].values,[1.,3.])
        for other,alpha in [({},.5),({'w':Tensor([1.])},.5),({'w':Tensor([1.,2.],'f32')},.5),({'w':Tensor([float('nan'),0.])},.5),(right,True),(right,-1),(right,2),(right,float('nan'))]:
            with self.assertRaises(ValueError):blends.interpolate(left,other,alpha,finite,mix)
        with self.assertRaises(ValueError):blends.interpolate(left,right,.5,finite,lambda *_:Tensor([float('inf'),0.]))

    def test_diagnostic_keeps_raw_failures_and_closes_runtime(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,_=self.fixture(root)
            runtime=types.SimpleNamespace(tokenizer=Tokenizer(),backend='cpu-contract-double',closed=False)
            def close():runtime.closed=True
            runtime.close=close
            runtime.score=lambda packed:{'scores':list(range(len(packed['positions']))),'actualBackbonePythonForwards':1}
            result=blends.diagnostic(s,'b50-f50',{'id':'cpu-only'},root/'diagnostic',loader=lambda *_:runtime)
            self.assertTrue(runtime.closed);self.assertEqual(result['rows'],60);self.assertFalse(result['qualified'])
            rows=training.read_rows(root/'diagnostic/raw.jsonl')
            self.assertEqual(len(rows),60);self.assertTrue(all(r['actualBackbonePythonForwards']==1 for r in rows))
            self.assertEqual(result['composition']['alpha'],.5)
            with self.assertRaises(FileExistsError):blends.diagnostic(s,'b50-f50',{'id':'cpu-only'},root/'diagnostic',loader=lambda *_:runtime)
            with self.assertRaises(ValueError):blends.diagnostic(s,'other',{'id':'cpu-only'},root/'wrong',loader=lambda *_:runtime)
            with self.assertRaises(RuntimeError):blends.diagnostic(s,'b75-f25',{'id':'cpu-only'},root/'failed',loader=lambda *_:(_ for _ in ()).throw(RuntimeError('load-failed')))
            self.assertFalse(probe.read(root/'failed/completion.json')['summaryWritten'])

    def test_cli_requires_immutable_inputs_and_records_guard_failures(self):
        import sys,time
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s,args=self.fixture(root);study=root/'blend/study.json'
            budget=root/'budget.json';now=time.time()*1000
            probe.write(budget,{'id':'cpu-budget','mode':'shared','authorizationRef':'CPU contract test','startUtcMs':now-1,'endUtcMs':now+60000})
            for argv in [['blend','prepare'],['blend','run']]:
                with patch.object(sys,'argv',argv),self.assertRaises(SystemExit):blends.main()
            argv=['blend','prepare','--legacy-study',str(args[0]),'--legacy-sha',args[1],'--f-study',str(args[2]),'--f-sha',args[3],'--destination',str(root/'cli')]
            with patch.object(sys,'argv',argv):blends.main()
            base=['blend','run','--study',str(study),'--expected-sha',probe.sha(study),'--budget',str(budget)]
            with patch.object(sys,'argv',base+['--arm','b75-f25']),patch.object(blends.guard,'run_guarded',return_value={'status':'finished','qualified':False}) as guard:
                blends.main();self.assertEqual(guard.call_args.args[2],s['sources'])
                self.assertIn('--expected-sha',guard.call_args.args[0])
            with patch.object(sys,'argv',base+['--arm','b75-f25']),self.assertRaises(SystemExit):blends.main()
            for arm,error in [('b50-f50',KeyboardInterrupt),('b25-f75',RuntimeError)]:
                with patch.object(sys,'argv',base+['--arm',arm]),patch.object(blends.guard,'run_guarded',side_effect=error),self.assertRaises(SystemExit):blends.main()
                self.assertIn(probe.read(root/f'blend/{arm}-execution.json')['status'],['failed','stopped'])
            argv=['blend','worker',*base[2:],'--arm','b75-f25']
            with patch.object(sys,'argv',argv),patch.object(blends,'diagnostic',return_value={'qualified':False}):blends.main()

    def test_model_bridge_uses_one_observed_forward_and_closes_on_setup_failure(self):
        import sys
        import evaluate_checkpoint as evaluation
        class Weight:
            shape=(1,);dtype='float32'
            def astype(self,_):return self
            def __rmul__(self,_):return self
            def __add__(self,_):return self
        class Value:
            def item(self):return True
        class Output:
            def __getitem__(self,key):return self
            def tolist(self):return [1.,2.]
        class Backbone:
            def __call__(self,tokens):return tokens
        class Model:
            def __init__(self):self.backbone=types.SimpleNamespace(model=Backbone());self.fail=False
            def trainable_parameters(self):return {'w':Weight()}
            def load_weights(self,weights,strict):self.loaded=(weights,strict)
            def eval(self):pass
            def parameters(self):return {}
            def __call__(self,tokens,positions,valid):
                self.backbone.model(tokens)
                if self.fail:raise ValueError('CPU forward failure')
                return Output()
        model=Model();cleared=[];factory=types.SimpleNamespace(build_scorer=lambda *args:(model,'cpu-tokenizer'))
        spec=types.SimpleNamespace(loader=types.SimpleNamespace(exec_module=lambda _:None))
        mx=types.ModuleType('mlx.core');mx.array=lambda x:x;mx.eval=lambda *a:None;mx.load=lambda path:{'w':Weight()};mx.isfinite=lambda p:True;mx.all=lambda p:Value();mx.clear_cache=lambda:cleared.append(True);mx.float32='float32'
        utils=types.ModuleType('mlx.utils');utils.tree_flatten=lambda values:list(values.items());mlx=types.ModuleType('mlx');mlx.core=mx
        f=types.SimpleNamespace(training=training,evaluation=evaluation,protocol=protocol)
        s={'components':[{'root':'cpu','config':{'variant':'cpu','base':'cpu','seed':17,'dataFiles':{}}}]*2,'sources':{}}
        with patch.dict(sys.modules,{'mlx':mlx,'mlx.core':mx,'mlx.utils':utils}),patch.object(blends.importlib.util,'spec_from_file_location',return_value=spec),patch.object(blends.importlib.util,'module_from_spec',return_value=factory):
            runtime=blends.load_runtime(s,'b50-f50',{'id':'cpu'},f,[{'initialTrainableKeys':['w']}]*2)
            packed={'tokens':[1,2],'positions':[0,1]};result=runtime.score(packed)
            self.assertEqual(result['actualBackbonePythonForwards'],1);self.assertEqual(result['scores'],[1.,2.])
            model.fail=True
            with self.assertRaises(evaluation.ForwardFailure) as error:runtime.score(packed)
            self.assertEqual(error.exception.actualBackbonePythonForwards,1)
            with patch.object(training,'BackboneCounter',side_effect=RuntimeError('CPU profiler')):
                with self.assertRaises(evaluation.ForwardFailure) as error:runtime.score(packed)
                self.assertIsNone(error.exception.actualBackbonePythonForwards)
            runtime.close();self.assertEqual(len(cleared),1)
            with patch.object(model,'load_weights',side_effect=RuntimeError('CPU setup failure')):
                with self.assertRaises(RuntimeError):blends.load_runtime(s,'b50-f50',{'id':'cpu'},f,[{'initialTrainableKeys':['w']}]*2)
            self.assertEqual(len(cleared),2)
        self.assertNotIn('mlx.core',sys.modules)


if __name__=='__main__':unittest.main()
