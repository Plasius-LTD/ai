"""Numerical routing and strict runtime boundaries, using CPU-only tiny arrays."""
import copy
import math
from pathlib import Path
import types
import unittest
from unittest.mock import patch
import field_heads as typed
import domain
import training
import evaluate_checkpoint as evaluation


def mapped(a,fn):return [mapped(v,fn) for v in a] if isinstance(a,list) else fn(a)

def paired(a,b,fn):
    if isinstance(a,list) or isinstance(b,list):
        if not isinstance(a,list):a=[a]*len(b)
        if not isinstance(b,list):b=[b]*len(a)
        if len(a)==1 and len(b)>1:a=a*len(b)
        if len(b)==1 and len(a)>1:b=b*len(a)
        return [paired(x,y,fn) for x,y in zip(a,b)]
    return fn(a,b)


class Tiny:
    def __init__(self,value):self.value=copy.deepcopy(value)
    @property
    def shape(self):
        value=self.value;shape=[]
        while isinstance(value,list):shape.append(len(value));value=value[0]
        return tuple(shape)
    dtype='float32'
    def astype(self,dtype):return self
    def tolist(self):return copy.deepcopy(self.value)
    def __getitem__(self,key):
        if isinstance(key,tuple) and key==(Ellipsis,None):
            def expand(v):return [expand(x) for x in v] if isinstance(v,list) else [v]
            return Tiny(expand(self.value))
        if isinstance(key,tuple) and isinstance(key[0],Tiny):
            rows,positions=key
            return Tiny([[self.value[r[0]][p] for p in pos] for r,pos in zip(rows.value,positions.value)])
        if isinstance(key,tuple) and key[1] is None:return Tiny([[v] for v in self.value[key[0]]])
        if isinstance(key,tuple):return Tiny(self.value[key[0]][key[1]])
        return Tiny(self.value[key])
    def __pow__(self,n):return Tiny(mapped(self.value,lambda v:v**n))
    def __add__(self,n):return Tiny(paired(self.value,n.value if isinstance(n,Tiny) else n,lambda a,b:a+b))
    def __mul__(self,n):return Tiny(paired(self.value,n.value if isinstance(n,Tiny) else n,lambda a,b:a*b))
    def squeeze(self,axis):
        assert axis==-1
        def squeeze(v):
            if v and all(not isinstance(x,list) for x in v):assert len(v)==1;return v[0]
            return [squeeze(x) for x in v]
        return Tiny(squeeze(self.value))


class MX:
    float32='float32'
    def __init__(self,weights=None):self.weights=weights;self.clears=0
    def array(self,v):return Tiny(v)
    def arange(self,n):return Tiny(list(range(n)))
    def mean(self,t,axis,keepdims):
        assert axis==-1 and keepdims
        def avg(v):
            return [sum(v)/len(v)] if all(not isinstance(x,list) for x in v) else [avg(x) for x in v]
        return Tiny(avg(t.value))
    def rsqrt(self,t):return Tiny(mapped(t.value,lambda v:1/math.sqrt(v)))
    def stack(self,values,axis):
        assert axis==-1
        return Tiny([[[v.value[b][q] for v in values] for q in range(len(values[0].value[b]))] for b in range(len(values[0].value))])
    def take_along_axis(self,values,ids,axis):
        assert axis==-1
        return Tiny([[[v[i] for i in indexes] for v,indexes in zip(batch,index_batch)] for batch,index_batch in zip(values.value,ids.value)])
    def where(self,valid,values,otherwise):return Tiny([[v if ok else otherwise for ok,v in zip(a,b)] for a,b in zip(valid.value,values.value)])
    def eval(self,*args):pass
    def load(self,path):return self.weights
    def clear_cache(self):self.clears+=1
    def isfinite(self,p):return True
    def all(self,p):return types.SimpleNamespace(item=lambda:bool(p))


class Backbone:
    def __init__(self):self.calls=0;self.layers=['existing']
    def __call__(self,tokens):self.calls+=1;return Tiny([[[3.,4.],[0.,2.],[2.,0.]]])


class FieldHeadNumericalTests(unittest.TestCase):
    def test_normalisation_and_field_head_independence_with_one_backbone_call(self):
        mx=MX();backbone=Backbone();base=types.SimpleNamespace(backbone=types.SimpleNamespace(model=backbone,layers=backbone.layers))
        definitions=[]
        class Head:
            def __init__(self,value):self.value=value
            def __call__(self,q):return Tiny([[[self.value] for _ in batch] for batch in q.value])
        def sequential(*layers):return Head(len(definitions)//2)
        def linear(a,b):definitions.append((a,b));return (a,b)
        nn=types.SimpleNamespace(Module=object,Sequential=sequential,Linear=linear,LeakyReLU=lambda n:n)
        model=typed.build_model(base,['mode','resource'],nn,mx)
        self.assertEqual(definitions,[(896,128),(128,1)]*2);self.assertIs(model.layers,backbone.layers)
        tokens=Tiny([[1,2,3]]);positions=Tiny([[0,1,2]]);valid=Tiny([[True,True,False]]);ids=Tiny([[0,1,0]])
        scores=model(tokens,positions,valid,ids).tolist()
        self.assertEqual(scores,[[1,2,-1e9]]);self.assertEqual(backbone.calls,1)
        model.heads[0]=Head(9)
        self.assertEqual(model(tokens,positions,valid,ids).tolist(),[[9,2,-1e9]])
        self.assertEqual(backbone.calls,2)
        q=typed.normalised_queries(backbone(tokens),Tiny([[0,2]]),mx).tolist()
        self.assertAlmostEqual(q[0][0][0],3/math.sqrt(12.5+1e-6))
        self.assertAlmostEqual(q[0][0][1],4/math.sqrt(12.5+1e-6))
        self.assertAlmostEqual(q[0][1][1],0)

    def fixture(self):
        fields=[g['id'] for g in domain.groups()];spec=typed.declaration(fields)
        params={f'p{i}':Tiny([i]) for i in range(100)};mx=MX(dict(params));events=[]
        class Model:
            def __init__(self):
                self.backbone=types.SimpleNamespace(model=Backbone());self.failed=False
            def trainable_parameters(self):return params
            def parameters(self):return params
            def load_weights(self,weights,strict):
                self.loaded=weights;self.strict=strict
            def eval(self):self.evaluating=True
            def __call__(self,tokens,positions,valid,ids):
                self.backbone.model(tokens);self.ids=ids.tolist()
                if self.failed:raise ValueError('CPU simulated forward failure')
                return Tiny([[float(i) for i in range(len(positions.value[0]))]])
        model=Model()
        def verify(*args):events.append('verified')
        f=types.SimpleNamespace(evaluation=types.SimpleNamespace(verify=verify,validate_weights=evaluation.validate_weights,ForwardFailure=evaluation.ForwardFailure),
                                training=types.SimpleNamespace(BackboneCounter=training.BackboneCounter))
        groups=[(name,2) for name in fields];ranges=[[i*2,i*2+2] for i in range(11)];positions=list(range(1,23))
        packed={'tokens':list(range(30)),'positions':positions,'ranges':ranges,'fieldGroups':groups,'fieldIds':typed.route_ids(groups,ranges,22,fields)}
        def build():events.append('built');return model,'CPU-tokenizer'
        runtime=typed.runtime(f,{'inputProfile':spec},{},Path('/CPU-only'),{'initialTrainableKeys':list(params)},build,mx,lambda x:list(x.items()))
        return runtime,model,mx,f,packed,events,spec,params

    def test_strict_loading_and_actual_call_profile(self):
        runtime,model,mx,f,p,events,spec,params=self.fixture()
        self.assertEqual(events,['verified','built']);self.assertFalse(model.strict);self.assertEqual(len(model.loaded),100)
        outcome=runtime.score(p,p['positions']);self.assertEqual(outcome['actualBackbonePythonForwards'],1)
        self.assertEqual(outcome['scores'],[float(i) for i in range(22)]);self.assertEqual(model.ids,[p['fieldIds']])
        self.assertEqual(runtime.tokenizer,'CPU-tokenizer');runtime.close();self.assertEqual(mx.clears,1)

    def test_tampered_metadata_fails_before_any_backbone_call(self):
        for key,change in [('fieldIds',lambda p:[False]+p['fieldIds'][1:]),
                           ('fieldIds',lambda p:[1]+p['fieldIds'][1:]),
                           ('fieldGroups',lambda p:[('unknown',2)]+p['fieldGroups'][1:])]:
            runtime,model,mx,f,p,events,spec,params=self.fixture();p[key]=change(p)
            with self.assertRaises(evaluation.ForwardFailure) as failure:runtime.score(p,p['positions'])
            self.assertEqual(failure.exception.actualBackbonePythonForwards,0)
            self.assertEqual(model.backbone.model.calls,0);runtime.close()
        runtime,model,mx,f,p,events,spec,params=self.fixture()
        with self.assertRaises(evaluation.ForwardFailure):runtime.score(p,list(reversed(p['positions'])))
        self.assertEqual(model.backbone.model.calls,0);runtime.close()

    def test_forward_failure_preserves_observed_count_and_cleanup(self):
        runtime,model,mx,f,p,events,spec,params=self.fixture();model.failed=True
        with self.assertRaises(evaluation.ForwardFailure) as failure:runtime.score(p,p['positions'])
        self.assertEqual(failure.exception.actualBackbonePythonForwards,1)
        runtime.close();self.assertEqual(mx.clears,1)

    def test_admission_and_missing_weights_never_default_or_build_early(self):
        runtime,model,mx,f,p,events,spec,params=self.fixture();runtime.close()
        cfg={'inputProfile':spec};meta={'initialTrainableKeys':list(params)}
        with patch.object(f.evaluation,'verify',side_effect=ValueError('source drift')):
            builder=unittest.mock.Mock()
            with self.assertRaises(ValueError):typed.runtime(f,cfg,{},Path('/CPU-only'),meta,builder,mx,lambda x:list(x.items()))
            builder.assert_not_called()
        for weights in [{k:v for k,v in params.items() if k!='p99'},
                        {**params,'p99':Tiny([1,2])}]:
            mx.weights=weights;before=mx.clears
            with self.assertRaises((ValueError,RuntimeError)):typed.runtime(f,cfg,{},Path('/CPU-only'),meta,lambda:(model,'CPU'),mx,lambda x:list(x.items()))
            self.assertEqual(mx.clears,before+1)
        before=mx.clears
        with self.assertRaises(RuntimeError):typed.runtime(f,cfg,{},Path('/CPU-only'),meta,lambda:(_ for _ in []).throw(RuntimeError('build failure')),mx,lambda x:list(x.items()))
        self.assertEqual(mx.clears,before+1)

if __name__=='__main__':unittest.main()
