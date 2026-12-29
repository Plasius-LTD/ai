"""CPU-only numerical/metadata/runtime contracts; these doubles never qualify a model."""
import copy
import math
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import Mock,patch
import dataset
import durable_training as core
import evaluate_checkpoint as evaluation
import literal_features as features
import protocol
import role_profile as profile
import training
from test_field_heads_runtime import Tiny,MX
from test_training import Tokenizer

class FeatureMX(MX):
    def array(self,value,dtype=None):return Tiny(value)
    def zeros(self,shape,dtype=None):return Tiny([[0.]*shape[1] for _ in range(shape[0])])
    def concatenate(self,values,axis):
        assert axis==-1
        def cat(items):
            if all(not isinstance(v,list) for v in items[0]):return sum(items,[])
            return [cat([v[i] for v in items]) for i in range(len(items[0]))]
        return Tiny(cat([v.value for v in values]))

class LiteralFeatureRuntimeTests(unittest.TestCase):
    def test_profile_engine_factory_geometry_and_runtime_dispatch(self):
        with tempfile.TemporaryDirectory() as temp:
            factory=Path(temp)/'factory.py';factory.write_text('from test_training import Tokenizer\ndef build_scorer(*args):return {"args":args},Tokenizer()\n')
            params={f'p{i}':i for i in range(60)};cleared=[]
            model=types.SimpleNamespace(trainable_parameters=lambda:params)
            f=types.SimpleNamespace(protocol=protocol,training=types.SimpleNamespace(FACTORY=factory,verify_admission=lambda *args:None))
            cfg={'inputProfile':profile.declaration(features.PROFILE),'variant':'CPU','base':'local-only','seed':17}
            def init(instance,factor,*args,**kwargs):
                self.assertIsNot(factor.training,f.training)
                instance.model,instance.tokenizer=kwargs['factory_loader']().build_scorer('CPU')
                instance.flatten=lambda p:list(p.items());instance.moments={k:(0.,0.) for k in params}
                instance.mx=types.SimpleNamespace(clear_cache=lambda:cleared.append(True))
            with patch.object(core.MLXEngine,'__init__',init),patch.object(features,'build_model',return_value=model) as build:
                engine=profile.ProfileEngine(f,cfg,{})
                self.assertEqual(build.call_args.args[1],features.architecture())
                value={'actualBackbonePythonForwards':1}
                with patch.object(core.MLXEngine,'update',return_value=value):
                    self.assertEqual(engine.update([0],1),value);engine.moments.pop('p59')
                    with self.assertRaises(ValueError) as failure:engine.update([0],2)
                    self.assertEqual(failure.exception.actualBackbonePythonForwards,1);self.assertTrue(failure.exception.uncommittedUpdate)
                params.pop('p59')
                with self.assertRaises(ValueError):profile.ProfileEngine(f,cfg,{})
                self.assertEqual(cleared,[True])
                def runtime(factor,config,admission,checkpoint,meta,builder):
                    built,tokens=builder();self.assertIs(built,model);self.assertIsInstance(tokens,profile.TokenizerView);return 'CPU-runtime'
                ad={'sourceDigest':'a','dataDigest':'b','resourceAdmissionId':'CPU'}
                with patch.object(features,'runtime',side_effect=runtime):self.assertEqual(profile.runtime(f,cfg,ad,None,{}),'CPU-runtime')
                self.assertEqual(build.call_args.args[0],{'args':('CPU',ad,'local-only',17)})

    def test_fresh_head_widening_preserves_weights_and_all_scores_use_one_backbone(self):
        mx=FeatureMX();first=types.SimpleNamespace(weight=Tiny([[1.,1.]+[0.]*894 for _ in range(128)]),bias=Tiny([0.]*128))
        last=types.SimpleNamespace(weight=Tiny([[1.]+[0.]*127]),bias=Tiny([0.]))
        class Head:
            layers=[first,'original-activation',last]
            def __call__(self,queries):return Tiny([[[sum(x*w for x,w in zip(q,self.layers[0].weight.value[0]))] for q in batch] for batch in queries.value])
        class Body:
            def __init__(self):self.calls=0
            def __call__(self,tokens):self.calls+=1;return Tiny([[[3.,4.]+[0.]*894,[0.,2.]+[0.]*894]])
        body=Body();base=types.SimpleNamespace(backbone=types.SimpleNamespace(model=body,layers=['original']),head=Head())
        before=first.weight.tolist();bias=first.bias;final=last.weight
        model=features.build_model(base,features.architecture(),types.SimpleNamespace(Module=object),mx)
        self.assertEqual(first.weight.shape,(128,903));self.assertEqual([row[:896] for row in first.weight.value],before)
        self.assertTrue(all(row[896:]==[0.]*7 for row in first.weight.value));self.assertIs(first.bias,bias);self.assertIs(last.weight,final)
        self.assertIs(model.layers,base.backbone.layers)
        tokens=Tiny([[1,2]]);positions=Tiny([[0,1]]);valid=Tiny([[True,False]]);evidence=Tiny([[[1.,.5,0.,1.,.25,1.,.5],[0.]*7]])
        scores=model(tokens,positions,valid,evidence).tolist();expected=7/math.sqrt(25/896+1e-6)
        self.assertAlmostEqual(scores[0][0],expected);self.assertEqual(scores[0][1],-1e9);self.assertEqual(body.calls,1)
        first.weight.value[0][-1]=2.
        self.assertAlmostEqual(model(tokens,positions,valid,evidence).tolist()[0][0],expected+1.)
        before_calls=body.calls
        with self.assertRaises(ValueError):model(tokens,positions,valid,Tiny([[[0.]*6,[0.]*6]]))
        self.assertEqual(body.calls,before_calls)
        with self.assertRaises(ValueError):features.build_model(base,features.architecture(),types.SimpleNamespace(Module=object),mx)
        with self.assertRaises(ValueError):features.build_model(base,{},types.SimpleNamespace(Module=object),mx)
        with self.assertRaises(ValueError):features.build_model(types.SimpleNamespace(head=None),features.architecture(),types.SimpleNamespace(Module=object),mx)

    def fixture(self):
        spec=profile.declaration(features.PROFILE);params={f'p{i}':Tiny([float(i)]) for i in range(60)};mx=FeatureMX(dict(params));events=[]
        class Body:
            def __init__(self):self.calls=0
            def __call__(self,tokens):self.calls+=1;return tokens
        class Model:
            def __init__(self):self.backbone=types.SimpleNamespace(model=Body());self.failed=False
            def trainable_parameters(self):return params
            def parameters(self):return params
            def load_weights(self,weights,strict):self.loaded=weights;self.strict=strict
            def eval(self):pass
            def __call__(self,tokens,positions,valid,evidence):
                self.backbone.model(tokens);self.evidence=evidence.tolist()
                if self.failed:raise ValueError('CPU simulated forward failure')
                return Tiny([[float(i) for i in range(len(positions.value[0]))]])
        model=Model();f=types.SimpleNamespace(protocol=protocol,training=types.SimpleNamespace(BackboneCounter=training.BackboneCounter),
            evaluation=types.SimpleNamespace(verify=lambda *args:events.append('verified'),validate_weights=evaluation.validate_weights,ForwardFailure=evaluation.ForwardFailure))
        packet=dataset.rows('development',6)[0]['packet'];packed=protocol.pack(packet,Tokenizer());values=features.vectors(packet,protocol)
        packed.update(featurePacket=copy.deepcopy(packet),literalFeatures=values,literalFeatureSha256=features.fingerprint(values))
        def build():events.append('built');return model,'CPU-tokenizer'
        rt=features.runtime(f,{'inputProfile':spec},{},Path('/CPU-only'),{'initialTrainableKeys':list(params)},build,mx,lambda p:list(p.items()))
        return rt,model,mx,f,packed,events,spec,params

    def test_strict_runtime_loading_scoring_and_failure_cleanup(self):
        rt,model,mx,f,p,events,spec,params=self.fixture();self.assertEqual(events,['verified','built']);self.assertEqual(len(model.loaded),60);self.assertFalse(model.strict)
        outcome=rt.score(p,p['positions']);self.assertEqual(outcome['actualBackbonePythonForwards'],1);self.assertEqual(model.evidence,[p['literalFeatures']]);self.assertEqual(outcome['scores'],[float(i) for i in range(len(p['positions']))])
        model.failed=True
        with self.assertRaises(evaluation.ForwardFailure) as failure:rt.score(p,p['positions'])
        self.assertEqual(failure.exception.actualBackbonePythonForwards,1);rt.close();self.assertEqual(mx.clears,1)

    def test_metadata_tampering_never_invokes_backbone(self):
        for change in ['vector','hash','packet','position','missing']:
            rt,model,mx,f,p,events,spec,params=self.fixture()
            if change=='vector':p['literalFeatures'][0][0]=.123
            if change=='hash':p['literalFeatureSha256']='0'*64
            if change=='packet':p['featurePacket']['context']+='changed'
            if change=='position':p['positions']=[False]+p['positions'][1:]
            if change=='missing':del p['featurePacket']
            with self.assertRaises(evaluation.ForwardFailure) as failure:rt.score(p,p['positions'])
            self.assertEqual(failure.exception.actualBackbonePythonForwards,0);self.assertEqual(model.backbone.model.calls,0);rt.close()

    def test_admission_geometry_and_weight_drift_reject_before_loading(self):
        rt,model,mx,f,p,events,spec,params=self.fixture();rt.close();cfg={'inputProfile':spec};meta={'initialTrainableKeys':list(params)}
        builder=Mock()
        with patch.object(f.evaluation,'verify',side_effect=ValueError('source drift')):
            with self.assertRaises(ValueError):features.runtime(f,cfg,{},Path('/CPU'),meta,builder,mx,lambda p:list(p.items()))
            builder.assert_not_called()
        with self.assertRaises(ValueError):features.runtime(f,{'inputProfile':{'architecture':{}}},{},Path('/CPU'),meta,builder,mx,lambda p:list(p.items()))
        builder.assert_not_called()
        for weights in [{k:v for k,v in params.items() if k!='p59'},{**params,'p59':Tiny([1.,2.])}]:
            mx.weights=weights;before=mx.clears
            with self.assertRaises((ValueError,RuntimeError)):features.runtime(f,cfg,{},Path('/CPU'),meta,lambda:(model,'CPU'),mx,lambda p:list(p.items()))
            self.assertEqual(mx.clears,before+1)
        before=mx.clears
        with self.assertRaises(RuntimeError):features.runtime(f,cfg,{},Path('/CPU'),meta,lambda:(_ for _ in []).throw(RuntimeError('CPU build failure')),mx,lambda p:list(p.items()))
        self.assertEqual(mx.clears,before+1)

    def test_feature_preparation_is_inside_original_timer_without_global_mutation(self):
        packet=dataset.rows('development',6)[0]['packet'];records=[{'packet':packet}];now=[0.];outputs=[];original_score=protocol.score;real=features.vectors
        def evaluate(records,tokenizer,forward,write,clock=lambda:now[0]):
            value=protocol.score(records[0]['packet'],tokenizer,forward,clock);write(value);return value
        def observed(packet,dependency):now[0]+=.03;return real(packet,dependency)
        def forward(packed):
            self.assertEqual(packed['featurePacket'],packet);self.assertEqual(packed['literalFeatureSha256'],features.fingerprint(packed['literalFeatures']))
            now[0]+=.01;return list(range(len(packed['positions'])))
        with patch.object(features,'vectors',side_effect=observed):
            for clock in [lambda:now[0],None]:
                result=features.featured_evaluation(evaluate,records,Tokenizer(),forward,outputs.append,clock)
                self.assertAlmostEqual(result['elapsedMs'],40.);self.assertFalse(result['timedOut'])
        self.assertIs(protocol.score,original_score);self.assertEqual(len(outputs),2)

    def test_variable_menus_padding_and_invalid_bound_records(self):
        packet=dataset.rows('development',6)[0]['packet'];packet['groups']=[{'id':'resource','choices':['heat','cold']},{'id':'mode','choices':['act','wait']}]
        other=copy.deepcopy(packet);other['groups'][0]['choices'].append('light')
        rows=[]
        for packet in [packet,other]:
            evidence=features.vectors(packet,protocol);sha=features.fingerprint(evidence)
            rows.append({'pack':{'positions':list(range(len(evidence)))},'literalFeatures':evidence,'literalFeatureSha256':sha,'originalEncodingDigest':'tokens','encodingDigest':features.encoding_digest('tokens',sha,protocol)})
        batch=features.collate(rows,lambda r:{'valid':[[True]*4+[False],[True]*5]},protocol)
        self.assertEqual(batch['literalFeatures'][0][-1],[0.]*7);self.assertEqual(batch['literalFeatures'][0][:4],rows[0]['literalFeatures'])
        for bad in [[],[{}]]:
            with self.assertRaises(ValueError):features.collate(bad,lambda r:{'valid':[[True]*4]},protocol)
        with self.assertRaises(ValueError):features.collate(rows,lambda r:{'valid':[]},protocol)
        with self.assertRaises(ValueError):features.collate(rows,lambda r:{'valid':[[False]*5,[True]*5]},protocol)
        with self.assertRaises(ValueError):features.prepare([{}],Tokenizer(),lambda rows,t:[],protocol)
        with self.assertRaises(ValueError):features.vectors({**packet,'context':'invalid JSON'},protocol)

if __name__=='__main__':unittest.main()
