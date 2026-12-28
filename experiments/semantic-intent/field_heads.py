"""Explicit host field routing; no phrase interpretation, gold routing or eager ML."""
import hashlib
import types

PROFILE='field-typed-heads.v1'


def checked_fields(fields):
    if (not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=64
            or any(not isinstance(x,str) or not x for x in fields) or len(set(fields))!=len(fields)):
        raise ValueError('Distinct declared field identities required')
    return tuple(fields)


def declaration(fields):
    fields=checked_fields(fields)
    if len(fields)!=11:raise ValueError('All eleven original semantic fields required')
    return {'id':PROFILE,'text':'','textSha256':hashlib.sha256(b'').hexdigest(),
            'queryPolicy':'original-field-question.v1',
            'architecture':{'id':'independent-field-mlp.v1','fields':list(fields),'hiddenSize':896,'headWidth':128,
                            'activation':'leaky-relu0.1','routing':'group-id-metadata.v1',
                            'initialisation':'original-factory-then-eleven-independent-heads.v1',
                            'trainableTensors':100,'momentTensors':200}}


def route_ids(groups,ranges,total,fields):
    fields=checked_fields(fields)
    if type(total) is not int or not 1<=total<=256:raise ValueError('Complete bounded query count required')
    if not isinstance(groups,(list,tuple)) or not isinstance(ranges,(list,tuple)) or len(groups)!=len(fields) or len(ranges)!=len(groups):
        raise ValueError('Every declared field and range required')
    result=[];seen=set()
    for group,span in zip(groups,ranges):
        if not isinstance(group,(list,tuple)) or len(group)!=2:raise ValueError('Host field/count metadata required')
        name,count=group
        if not isinstance(name,str) or name not in fields or name in seen or type(count) is not int or not 2<=count<=256:
            raise ValueError('Known unique field and full menu required')
        if (not isinstance(span,(list,tuple)) or len(span)!=2 or any(type(x) is not int for x in span)
                or span[0]!=len(result) or span[1]!=span[0]+count or span[1]>total):
            raise ValueError('Contiguous complete field ranges required')
        seen.add(name);result.extend([fields.index(name)]*count)
    if len(result)!=total:raise ValueError('Every query must have a field')
    return result


def collate_with_fields(records,collate,fields):
    batch=collate(records)
    if len(batch['valid'])!=len(records) or len(batch['positions'])!=len(records):raise ValueError('Complete typed batch required')
    routed=[]
    for row,valid,positions in zip(records,batch['valid'],batch['positions']):
        n=len(row['pack']['positions'])
        if len(valid)!=len(positions) or len(valid)<n or valid!=[True]*n+[False]*(len(valid)-n) or any(type(v) is not bool for v in valid):
            raise ValueError('Only explicit trailing padding may be invalid')
        groups=[(name,len(choices)) for name,choices in row['queryMap']]
        routed.append(route_ids(groups,row['pack']['ranges'],n,fields)+[0]*(len(valid)-n))
    return {**batch,'fieldIds':routed}


def forward_grouped(training,network,batch,array,logsumexp,mean):
    logits=network(array(batch['tokens']),array(batch['positions']),array(batch['valid']),array(batch['fieldIds']))
    return training.grouped_loss(logits,batch['ranges'],batch['labels'],logsumexp,mean)


def training_view(f,fields):
    fields=checked_fields(fields);original=f.training
    view={**vars(original),
          'collate':lambda rows:collate_with_fields(rows,original.collate,fields),
          'forward_grouped':lambda network,batch,array,lse,mean:forward_grouped(original,network,batch,array,lse,mean)}
    return types.SimpleNamespace(**{**vars(f),'training':types.SimpleNamespace(**view)})


def validate_counts(parameters,moments,spec,*,parameters_only=False):
    geometry=spec['architecture']
    if not isinstance(parameters,dict) or len(parameters)!=geometry['trainableTensors']:raise ValueError('Exact declared trainable tensor count required')
    if type(parameters_only) is not bool:raise ValueError('Explicit parameter-only check required')
    if parameters_only:
        if moments is not None:raise ValueError('Parameter-only checks cannot accept optimizer state')
        return
    if (not isinstance(moments,dict) or set(moments)!=set(parameters)
            or any(not isinstance(pair,(list,tuple)) or len(pair)!=2 for pair in moments.values())
            or sum(len(pair) for pair in moments.values())!=geometry['momentTensors']):
        raise ValueError('Every parameter requires both declared AdamW moment tensors')


def normalised_queries(hidden,positions,mx):
    rows=mx.arange(hidden.shape[0])[:,None]
    queries=hidden[rows,positions].astype(mx.float32)
    return queries*mx.rsqrt(mx.mean(queries**2,axis=-1,keepdims=True)+1e-6)


def routed_scores(queries,heads,field_ids,mx):
    values=mx.stack([head(queries).squeeze(-1) for head in heads],axis=-1)
    return mx.take_along_axis(values,field_ids[...,None],axis=-1).squeeze(-1)


def build_model(base,fields,nn=None,mx=None):
    fields=checked_fields(fields)
    if nn is None:import mlx.nn as nn
    if mx is None:import mlx.core as mx
    class FieldScorer(nn.Module):
        def __init__(self):
            super().__init__();self.backbone=base.backbone
            self.heads=[nn.Sequential(nn.Linear(896,128),nn.LeakyReLU(.1),nn.Linear(128,1)) for _ in fields]
        @property
        def layers(self):return self.backbone.layers
        def __call__(self,tokens,positions,valid,field_ids):
            hidden=self.backbone.model(tokens)
            queries=normalised_queries(hidden,positions,mx)
            return mx.where(valid,routed_scores(queries,self.heads,field_ids,mx),-1e9)
    return FieldScorer()


def routed_evaluation(evaluate_rows,records,tokenizer,forward,write,fields,clock=None):
    """Reuse the exact evaluator code with a local explicit protocol dependency."""
    fields=checked_fields(fields);original=evaluate_rows.__globals__['protocol']
    def score(packet,wrapped,invoke,timer):
        def typed(packed):
            groups=[(g['id'],len(g['choices'])) for g in packet['groups']]
            ids=route_ids(groups,packed['ranges'],len(packed['positions']),fields)
            return invoke({**packed,'fieldGroups':groups,'fieldIds':ids})
        return original.score(packet,wrapped,typed,timer)
    protocol=types.SimpleNamespace(**{**vars(original),'score':score})
    evaluate=types.FunctionType(evaluate_rows.__code__,{**evaluate_rows.__globals__,'protocol':protocol},
                                evaluate_rows.__name__,evaluate_rows.__defaults__,evaluate_rows.__closure__)
    if clock is None:return evaluate(records,tokenizer,forward,write)
    return evaluate(records,tokenizer,forward,write,clock)


def runtime(f,cfg,ad,checkpoint,meta,builder,mx=None,flatten=None):
    f.evaluation.verify(cfg,ad,checkpoint)  # Before array/model imports or construction.
    fields=checked_fields(cfg['inputProfile']['architecture']['fields'])
    if mx is None:import mlx.core as mx
    if flatten is None:from mlx.utils import tree_flatten as flatten
    model=None
    try:
        model,tokenizer=builder()
        expected=dict(flatten(model.trainable_parameters()));weights=mx.load(str(checkpoint/'model.safetensors'))
        validate_counts(expected,None,cfg['inputProfile'],parameters_only=True)
        f.evaluation.validate_weights(expected,weights,meta['initialTrainableKeys'],lambda p:bool(mx.all(mx.isfinite(p)).item()))
        model.load_weights(list(weights.items()),strict=False);model.eval();mx.eval(model.parameters())
    except BaseException:
        model=None;mx.clear_cache();raise
    class Runtime:
        backend='mlx-public-field-head-development'
        def __init__(self):self.tokenizer=tokenizer
        def score(self,prepared,positions):
            counter=None
            try:
                ids=route_ids(prepared['fieldGroups'],prepared['ranges'],len(positions),fields)
                supplied=prepared['fieldIds']
                if (positions!=prepared['positions'] or any(type(p) is not int for p in positions)
                        or not isinstance(supplied,list) or any(type(i) is not int for i in supplied) or ids!=supplied):
                    raise ValueError('Authoritative field routing metadata differs')
                with f.training.BackboneCounter(model.backbone.model) as counter:
                    values=model(mx.array([prepared['tokens']]),mx.array([positions]),mx.array([[True]*len(positions)]),mx.array([ids]));mx.eval(values)
                return {'scores':values[0,:len(positions)].tolist(),'actualBackbonePythonForwards':counter.count}
            except Exception as failure:
                raise f.evaluation.ForwardFailure(str(failure),counter.count if counter is not None else 0) from failure
        def close(self):
            nonlocal model
            model=None;mx.clear_cache()
    return Runtime()
