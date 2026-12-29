"""CPU continuation contracts. Synthetic engines never qualify semantic models."""
import copy
import json
import math
from pathlib import Path
import tempfile
import unittest
import durable_training as durable
import training_state as store
import test_language_trial
import language_trial as trial
from test_training import Tokenizer
from test_training_state import Tensor,save,load


class Engine:
    instances=[]
    def __init__(self,f,cfg,ad):
        self.f=f;self.cfg=cfg;self.rows=f.training.read_rows(Path(cfg['dataRoot'])/'training.jsonl');dev=f.training.read_rows(Path(cfg['dataRoot'])/'development.jsonl')
        self.identity={'kind':'CPU-only-contract'};self.w=1.;self.moments={};self.key=17;self.closed=False;self.calls=[]
        a=f.training.prepare(self.rows,Tokenizer());b=f.training.prepare(dev,Tokenizer())
        self.audit={'trainingRows':len(a),'developmentRows':len(b),'maxTrainingTokens':max(len(x['pack']['tokens']) for x in a),'maxDevelopmentTokens':max(len(x['pack']['tokens']) for x in b),'truncated':0,'backbonePasses':0}
        Engine.instances.append(self)
    @property
    def parameters(self):return {'w':Tensor(self.w)}
    @property
    def moment_tensors(self):return {k:(Tensor(v[0]),Tensor(v[1])) for k,v in self.moments.items()}
    @property
    def rng(self):return [Tensor(self.key,(2,),'uint32')]
    def finite(self,v):return math.isfinite(v.value)
    def save_arrays(self,p,a):save(p,a)
    def load_arrays(self,p):return load(p)
    def restore(self,s):self.w=s['parameters']['w'].value;self.moments={k:(v[0].value,v[1].value) for k,v in s['moments'].items()};self.key=s['rng'][0].value
    def update(self,indices,step):
        self.calls.append(step)
        gradient=.01*self.key+sum(indices)/10000;value=self.w**2
        updated,self.moments,clip=self.f.training.adamw_step({'w':self.w},{'w':gradient},self.moments,step,self.cfg['optimizer'])
        self.w=updated['w'];self.key+=1
        return {'loss':value,'supervisedFieldDecisions':len(indices)*11,'actualBackbonePythonForwards':1,'elapsedMs':0,**clip}
    def close(self):self.closed=True


class DurableTrainingTests(unittest.TestCase):
    def fixture(self,root):
        helper=test_language_trial.LanguageTrialTests();self.addCleanup(helper.doCleanups)
        inputs=root/'inputs';inputs.mkdir()
        study,_=helper.fixture(inputs);f,_=trial.verify(study);cfg={**study['config'],'updates':6}
        return f,cfg,study
    def run_stage(self,root,f,cfg,study,name,**kwargs):
        ad=trial.training_admission({**study,'config':cfg},f,name)
        return durable.train_stage(f,cfg,ad,root/name/'train',root/name/'states','a'*64,loader=Engine,interval=2,**kwargs)
    def test_interrupted_then_resumed_matches_uninterrupted_state_exactly(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);f,cfg,s=self.fixture(root);full=self.run_stage(root,f,cfg,s,'full')
            class Fail(Engine):
                def update(self,indices,step):
                    if step==3:raise RuntimeError('simulated interruption')
                    return super().update(indices,step)
            ad=trial.training_admission({**s,'config':cfg},f,'interrupted')
            with self.assertRaises(RuntimeError):durable.train_stage(f,cfg,ad,root/'interrupted/train',root/'interrupted/states','a'*64,loader=Fail,interval=2)
            completion=json.loads((root/'interrupted/train/completion.json').read_text());self.assertEqual(completion['completedUpdates'],2);self.assertFalse(completion['checkpointWritten'])
            receipt=json.loads((root/'interrupted/train/snapshots.jsonl').read_text().splitlines()[-1])
            result=self.run_stage(root,f,cfg,s,'resumed',resume=(receipt['path'],receipt['sha256'],root/'interrupted/states'))
            self.assertEqual(result['newUpdates'],4);self.assertEqual(result['historicalUpdates'],2)
            self.assertEqual((root/'resumed/train/model.safetensors').read_bytes(),(root/'full/train/model.safetensors').read_bytes())
            self.assertEqual(Engine.instances[-1].key,Engine.instances[-3].key)
            a=[json.loads(x) for x in (root/'resumed/train/updates.jsonl').read_text().splitlines()];b=[json.loads(x) for x in (root/'full/train/updates.jsonl').read_text().splitlines()]
            self.assertEqual([(x['update'],x['rowIds'],x['loss']) for x in a],[(x['update'],x['rowIds'],x['loss']) for x in b])
            self.assertTrue(all(e.closed for e in Engine.instances))
            f.evaluation.verify(cfg,f.development_admission(cfg,s['baseFiles'],root/'resumed/train',{'id':'CPU-only'}),root/'resumed/train')
    def test_declared_extension_and_complete_snapshot_export_preserve_real_compute_counts(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);f,cfg,s=self.fixture(root);first=self.run_stage(root,f,{**cfg,'updates':3},s,'first')
            resume=(first['snapshotPath'],first['snapshotSha256'],root/'first/states')
            result=self.run_stage(root,f,cfg,s,'extended',resume=resume)
            self.assertEqual((result['historicalUpdates'],result['newUpdates']),(3,3));self.assertEqual(Engine.instances[-1].calls,[4,5,6])
            exported=self.run_stage(root,f,{**cfg,'updates':3},s,'exported',resume=resume)
            self.assertEqual(exported['newUpdates'],0);self.assertEqual(Engine.instances[-1].calls,[])
            changed={**cfg,'optimizer':{**cfg['optimizer'],'learningRate':.0002}}
            with self.assertRaises(ValueError):self.run_stage(root,f,changed,s,'drift',resume=resume)
            self.assertTrue(Engine.instances[-1].closed)
            with self.assertRaises(FileExistsError):self.run_stage(root,f,cfg,s,'extended')

    def test_original_state_observation_is_passive_and_cleans_trace_on_failure(self):
        import sys,types
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);f,cfg,study=self.fixture(root);cfg={**cfg,'updates':50};ad=trial.training_admission({**study,'config':cfg},f,'CPU-original');traces=[]
            mx=types.ModuleType('mlx.core');mx.random=types.SimpleNamespace(state=[Tensor(17,(2,),'uint32')]);mx.eval=lambda *a:None;mx.save_safetensors=save
            mx.isfinite=lambda x:math.isfinite(x.value);mx.all=lambda x:types.SimpleNamespace(item=lambda:x)
            def original(config,admission,dest):
                dest=Path(dest);dest.mkdir();rows=f.training.read_rows(Path(cfg['dataRoot'])/'training.jsonl');plan=f.training.plan_batches(len(rows),50,cfg['batchSize'],cfg['seed'])
                journal=[{'update':i+1,'rowIds':[rows[k]['id'] for k in ids],'actualBackbonePythonForwards':1} for i,ids in enumerate(plan)]
                (dest/'updates.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in journal))
                body=types.SimpleNamespace(backbone=types.SimpleNamespace(model=object()))
                frame=types.SimpleNamespace(f_code=original.__code__,f_locals={'model':body})
                traces[-1](frame,'line',None)
                frame.f_locals={'updated':{'w':Tensor(1.)},'state':{'w':(Tensor(.1),Tensor(.2))}}
                result={'completedUpdates':50,'modelSha256':'CPU-no-model'};traces[-1](frame,'return',result);return result
            proxy=types.SimpleNamespace(**vars(f));proxy.training=types.SimpleNamespace(**vars(f.training));proxy.training.run_training=original
            with patch.dict(sys.modules,{'mlx':types.ModuleType('mlx'),'mlx.core':mx}),patch.object(durable.sys,'gettrace',return_value=None),patch.object(durable.sys,'settrace',side_effect=traces.append),patch.object(durable,'runtime_identity',return_value={'CPU':'only'}):
                result=durable.original_with_state(proxy,cfg,ad,root/'original',root/'states','a'*64)
                self.assertEqual(result['newUpdates'],50);self.assertIsNone(traces[-1]);self.assertTrue(Path(result['snapshotPath']).is_dir())
                with self.assertRaises(ValueError):durable.original_with_state(proxy,{**cfg,'updates':25},trial.training_admission({**study,'config':{**cfg,'updates':25}},f,'CPU25'),root/'bad',root/'badstates','a'*64)
            with patch.object(durable.sys,'gettrace',return_value=object()):
                with self.assertRaises(ValueError):durable.original_with_state(proxy,cfg,ad,root/'traced',root/'tracedstates','a'*64)



# The bridge below exercises API/cleanup seams with CPU-only stubs. GPU parity is separate.
class Number(float):
    def __new__(cls,value,shape=(1,),dtype='float32'):
        obj=float.__new__(cls,value);obj.shape=tuple(shape);obj.dtype=dtype;return obj
    @property
    def value(self):return float(self)
    def item(self):return float(self)
    def tolist(self):return [0,int(self)]
    def astype(self,dtype):return Number(self,dtype=dtype)
    def __add__(self,x):return Number(float(self)+x)
    __radd__=__add__
    def __sub__(self,x):return Number(float(self)-x)
    def __rsub__(self,x):return Number(x-float(self))
    def __mul__(self,x):return Number(float(self)*x)
    __rmul__=__mul__
    def __truediv__(self,x):return Number(float(self)/x)
    def __pow__(self,x):return Number(float(self)**x)


class MLXBridgeTests(unittest.TestCase):
    def test_nonmutable_random_sentinel_preserves_both_full_words_and_rejects_invalid_state(self):
        import types
        class Key:
            shape=(2,);dtype='uint32'
            def __init__(self,words):self.words=words
            def tolist(self):return self.words
        class Sentinel:
            def __init__(self,key):self.key=key
            def __iter__(self):return iter([self.key])
            def __len__(self):return 1
            def __getitem__(self,index):return self.key if index==0 else (_ for _ in ()).throw(IndexError())
        sentinel=Sentinel(Key([0,17]));calls=[]
        def seed(value):calls.append(value);sentinel.key=Key([value>>32,value&0xffffffff])
        mx=types.SimpleNamespace(random=types.SimpleNamespace(state=sentinel,seed=seed),uint32='uint32',eval=lambda *a:None)
        for words in [[0,0],[0,17],[123456789,987654321],[0xffffffff,0xffffffff]]:
            durable.restore_rng(mx,[Key(words)])
            self.assertEqual(durable.capture_rng(mx)[0].tolist(),words)
            self.assertEqual(calls[-1],(words[0]<<32)|words[1])
        for words in [[True,1],[-1,2],[1,2**32],[1],[1.,2]]:
            before=len(calls)
            with self.assertRaises(ValueError):durable.restore_rng(mx,[Key(words)])
            self.assertEqual(len(calls),before)
        for values in [[],[Key([1,2]),Key([3,4])]]:
            with self.assertRaises(ValueError):durable.restore_rng(mx,values)
        bad=Key([1,2]);bad.dtype='float32'
        with self.assertRaises(ValueError):durable.restore_rng(mx,[bad])
        mx.random.seed=lambda value:None
        with self.assertRaises(RuntimeError):durable.restore_rng(mx,[Key([3,4])])

    def test_guarded_bridge_observes_forward_state_and_setup_failure_cleanup(self):
        import sys
        import types
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);helper=DurableTrainingTests();self.addCleanup(helper.doCleanups);f,cfg,study=helper.fixture(root)
            ad=trial.training_admission({**study,'config':cfg},f,'CPU-bridge')
            class Body:
                def __call__(self,tokens):return tokens
            class Model:
                def __init__(self):self.w=Number(1.);self.backbone=types.SimpleNamespace(model=Body());self.training=False
                def train(self):self.training=True
                def trainable_parameters(self):return {'w':self.w}
                def parameters(self):return {'w':self.w}
                def update(self,values):self.w=values['w']
                def __call__(self,*args):self.backbone.model(args);return Number(self.w**2)
            class Bool:
                def __init__(self,value):self.value=value
                def item(self):return self.value
            mx=types.ModuleType('mlx.core');mx.__file__=str(root/'core-stub');Path(mx.__file__).write_text('CPU stub')
            class Sentinel:
                def __init__(self,values):self.values=values
                def __iter__(self):return iter(self.values)
                def __len__(self):return len(self.values)
                def __getitem__(self,key):return self.values[key]
            sentinel=Sentinel([Number(17,(2,),'uint32')]);mx.uint32='uint32'
            mx.random=types.SimpleNamespace(state=sentinel,seed=lambda value:setattr(sentinel,'values',[Number(value,(2,),'uint32')]))
            mx.array=lambda x:x;mx.logsumexp=lambda *a:None;mx.mean=lambda x:x;mx.stack=lambda x:x
            mx.eval=lambda *a:None;mx.sqrt=lambda x:Number(math.sqrt(x));mx.sum=lambda x:Number(x);mx.float32='float32';mx.isfinite=lambda x:math.isfinite(x);mx.all=lambda x:Bool(x);mx.default_device=lambda:'CPU-double'
            cleared=[];mx.clear_cache=lambda:cleared.append(True);mx.save_safetensors=lambda p,a:save(p,a);mx.load=lambda p:{k:Number(v.value,v.shape,v.dtype) for k,v in load(p).items()}
            nn=types.ModuleType('mlx.nn')
            def value_grad(model,loss):return lambda network,batch:(loss(network,batch),{'w':Number(.2)})
            nn.value_and_grad=value_grad;utils=types.ModuleType('mlx.utils');utils.tree_flatten=lambda x:list(x.items());utils.tree_unflatten=lambda x:dict(x)
            mlx=types.ModuleType('mlx');mlx.core=mx;mlx.nn=nn;factory=types.SimpleNamespace(build_scorer=lambda *a:(Model(),Tokenizer()))
            training_proxy=types.SimpleNamespace(**vars(f.training));training_proxy.forward_grouped=lambda network,batch,*a:network(batch)
            proxy=types.SimpleNamespace(**vars(f));proxy.training=training_proxy
            modules={'mlx':mlx,'mlx.core':mx,'mlx.nn':nn,'mlx.utils':utils}
            with patch.dict(sys.modules,modules),patch.object(durable.importlib.metadata,'version',return_value='CPU-only'):
                engine=durable.MLXEngine(proxy,cfg,ad,factory_loader=lambda:factory)
                self.assertTrue(engine.model.training);self.assertEqual(engine.update([0,1,2,3],1)['actualBackbonePythonForwards'],1)
                snapshot={'parameters':engine.parameters,'moments':engine.moments,'rng':engine.rng};engine.restore(snapshot)
                engine.save_arrays(root/'arrays',engine.parameters);self.assertEqual(set(engine.load_arrays(root/'arrays')),{'w'})
                training_proxy.forward_grouped=lambda *a:Number(1.)
                with self.assertRaises(RuntimeError):engine.update([0,1,2,3],2)
                engine.close();self.assertTrue(cleared)
                bad=types.SimpleNamespace(build_scorer=lambda *a:(_ for _ in ()).throw(RuntimeError('CPU setup fail')))
                with self.assertRaises(RuntimeError):durable.MLXEngine(proxy,cfg,ad,factory_loader=lambda:bad)
                with self.assertRaises(RuntimeError):durable.MLXEngine(proxy,cfg,{**ad,'purpose':'invalid'},factory_loader=lambda:factory)

if __name__=='__main__':unittest.main()
