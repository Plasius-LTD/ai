"""Untrusted literal observations for a learned head; no semantic selection or eager ML."""
import copy
import hashlib
import json
import math
import re
import struct
import types
import field_heads
import literal_index

PROFILE='literal-feature-head.v1'
POLICY='known-literal-features.v1'
WIDTH=7
ELIGIBLE=('resource','forbidden','strength','target')


def architecture():
    return {'id':'shared-literal-feature-mlp.v1','hiddenSize':896,'inputWidth':903,'headWidth':128,
            'featureWidth':WIDTH,'featureDtype':'float32','featurePolicy':POLICY,'eligibleFields':list(ELIGIBLE),
            'features':['wholePresent','boundedCount','firstStart','lastEnd','longestLength','specificity','partCoverage'],
            'initialisation':'fresh-original-head-seven-zero-columns.v1','trainableTensors':60,'momentTensors':120}


def validate_architecture(value):
    if (not isinstance(value,dict) or value!=architecture()
            or any(type(value.get(k)) is not int for k in ['hiddenSize','inputWidth','headWidth','featureWidth','trainableTensors','momentTensors'])):
        raise ValueError('Exact literal feature architecture required')
    return value


def vectors(packet,protocol):
    groups=protocol.validate(packet)
    try:body=json.loads(packet['context'][packet['context'].index('{'):])
    except (ValueError,TypeError) as error:raise ValueError('Original structured context required') from error
    choices=[c for g in groups for c in g['choices']]
    hits=literal_index.mentions(body,choices);request=body['originalRequest'];length=max(1,len(request));result=[]
    for group in groups:
        for choice in group['choices']:
            value=[0.]*WIDTH
            if group['id'] in ELIGIBLE:
                selected=[h for h in hits if h['identity']==choice]
                if selected:
                    specificity=max((h['end']-h['start'])/max(x['end']-x['start'] for x in hits if x['start']<=h['start'] and x['end']>=h['end']) for h in selected)
                    value[:6]=[1.,len(selected)/(1+len(selected)),min(h['start'] for h in selected)/length,
                               max(h['end'] for h in selected)/length,max(h['end']-h['start'] for h in selected)/length,specificity]
                parts=set(re.findall(r'\w+',choice))
                value[6]=sum(bool(re.search(r'(?<!\w)'+re.escape(part)+r'(?!\w)',request,re.IGNORECASE)) for part in parts)/len(parts) if parts else 0.
            result.append(value)
    validate_vectors(result,len(choices));return result


def validate_vectors(values,count=None):
    if (not isinstance(values,list) or not 1<=len(values)<=256 or count is not None and (type(count) is not int or len(values)!=count)
            or any(not isinstance(row,list) or len(row)!=WIDTH or any(type(x) is not float or not math.isfinite(x) or not 0<=x<=1 for x in row) for row in values)):
        raise ValueError('Complete finite bounded seven-float feature vectors required')
    return values


def fingerprint(values):
    validate_vectors(values)
    return hashlib.sha256(struct.pack('<II',len(values),WIDTH)+b''.join(struct.pack('<7f',*row) for row in values)).hexdigest()


def encoding_digest(original,feature_sha,protocol):
    return protocol.digest({'originalEncodingDigest':original,'literalFeatureFloat32Sha256':feature_sha,'featurePolicy':POLICY})


def prepare(records,tokenizer,original,protocol):
    encoded=original(records,tokenizer);result=[]
    if len(encoded)!=len(records):raise ValueError('Every original prepared record required')
    for row,value in zip(records,encoded):
        evidence=vectors(row['packet'],protocol);sha=fingerprint(evidence)
        result.append({**value,'literalFeatures':evidence,'literalFeatureSha256':sha,
                       'originalEncodingDigest':value['encodingDigest'],
                       'encodingDigest':encoding_digest(value['encodingDigest'],sha,protocol)})
    return result


def collate(records,original,protocol):
    if not isinstance(records,(list,tuple)) or not records:raise ValueError('Nonempty bound feature records required')
    for row in records:
        try:
            validate_vectors(row['literalFeatures'],len(row['pack']['positions']))
            sha=fingerprint(row['literalFeatures'])
            if row['literalFeatureSha256']!=sha or row['encodingDigest']!=encoding_digest(row['originalEncodingDigest'],sha,protocol):
                raise ValueError('Feature encoding identity differs')
        except (KeyError,TypeError) as error:raise ValueError('Bound original feature record required') from error
    batch=original(records);evidence=[]
    if len(batch['valid'])!=len(records):raise ValueError('Complete feature batch required')
    for row,valid in zip(records,batch['valid']):
        n=len(row['literalFeatures'])
        if len(valid)<n or valid!=[True]*n+[False]*(len(valid)-n) or any(type(x) is not bool for x in valid):
            raise ValueError('Only original trailing query padding may be invalid')
        evidence.append(copy.deepcopy(row['literalFeatures'])+[[0.]*WIDTH for _ in range(len(valid)-n)])
    return {**batch,'literalFeatures':evidence}


def training_view(f):
    original=f.training
    def forward(network,batch,array,logsumexp,mean):
        logits=network(array(batch['tokens']),array(batch['positions']),array(batch['valid']),array(batch['literalFeatures']))
        return original.grouped_loss(logits,batch['ranges'],batch['labels'],logsumexp,mean)
    training=types.SimpleNamespace(**{**vars(original),'prepare':lambda rows,t:prepare(rows,t,original.prepare,f.protocol),
                                     'collate':lambda rows:collate(rows,original.collate,f.protocol),'forward_grouped':forward})
    return types.SimpleNamespace(**{**vars(f),'training':training})


def build_model(base,geometry,nn=None,mx=None):
    validate_architecture(geometry)
    if nn is None:import mlx.nn as nn
    if mx is None:import mlx.core as mx
    try:first=base.head.layers[0]
    except (AttributeError,IndexError,TypeError) as error:raise ValueError('Original shared MLP head required') from error
    if tuple(first.weight.shape)!=(128,896):raise ValueError('Fresh original896-wide head required')
    first.weight=mx.concatenate([first.weight,mx.zeros((128,WIDTH),dtype=first.weight.dtype)],axis=-1)
    class FeatureScorer(nn.Module):
        def __init__(self):
            super().__init__();self.backbone=base.backbone;self.head=base.head
        @property
        def layers(self):return self.backbone.layers
        def __call__(self,tokens,positions,valid,features):
            if len(positions.shape)!=2 or valid.shape!=positions.shape or features.shape!=positions.shape+(WIDTH,):
                raise ValueError('Complete per-query feature tensor shape required')
            hidden=self.backbone.model(tokens);queries=field_heads.normalised_queries(hidden,positions,mx)
            logits=self.head(mx.concatenate([queries,features.astype(mx.float32)],axis=-1)).squeeze(-1)
            return mx.where(valid,logits,-1e9)
    return FeatureScorer()


def featured_evaluation(evaluate_rows,records,tokenizer,forward,write,clock=None):
    original=evaluate_rows.__globals__['protocol']
    def score(packet,wrapped,invoke,timer):
        def featured(packed):
            evidence=vectors(packet,original)
            return invoke({**packed,'featurePacket':copy.deepcopy(packet),'literalFeatures':evidence,
                           'literalFeatureSha256':fingerprint(evidence)})
        return original.score(packet,wrapped,featured,timer)
    protocol=types.SimpleNamespace(**{**vars(original),'score':score})
    evaluate=types.FunctionType(evaluate_rows.__code__,{**evaluate_rows.__globals__,'protocol':protocol},
                                evaluate_rows.__name__,evaluate_rows.__defaults__,evaluate_rows.__closure__)
    if clock is None:return evaluate(records,tokenizer,forward,write)
    return evaluate(records,tokenizer,forward,write,clock)


def runtime(f,cfg,ad,checkpoint,meta,builder,mx=None,flatten=None):
    f.evaluation.verify(cfg,ad,checkpoint)
    spec=cfg['inputProfile']
    validate_architecture(spec['architecture'])
    if mx is None:import mlx.core as mx
    if flatten is None:from mlx.utils import tree_flatten as flatten
    model=None
    try:
        model,tokenizer=builder();expected=dict(flatten(model.trainable_parameters()))
        field_heads.validate_counts(expected,None,spec,parameters_only=True)
        weights=mx.load(str(checkpoint/'model.safetensors'))
        f.evaluation.validate_weights(expected,weights,meta['initialTrainableKeys'],lambda p:bool(mx.all(mx.isfinite(p)).item()))
        model.load_weights(list(weights.items()),strict=False);model.eval();mx.eval(model.parameters())
    except BaseException:model=None;mx.clear_cache();raise
    class Runtime:
        backend='mlx-public-literal-feature-development'
        def __init__(self):self.tokenizer=tokenizer
        def score(self,prepared,positions):
            counter=None
            try:
                packet=prepared['featurePacket'];evidence=vectors(packet,f.protocol)
                if (f.protocol.digest(packet)!=prepared['packetDigest'] or positions!=prepared['positions']
                        or any(type(p) is not int for p in positions) or len(positions)!=len(evidence)):
                    raise ValueError('Original feature packet/positions differ')
                validate_vectors(prepared['literalFeatures'],len(positions))
                if prepared['literalFeatures']!=evidence or prepared['literalFeatureSha256']!=fingerprint(evidence):
                    raise ValueError('Authoritative feature input differs')
                with f.training.BackboneCounter(model.backbone.model) as counter:
                    values=model(mx.array([prepared['tokens']]),mx.array([positions]),mx.array([[True]*len(positions)]),mx.array([evidence],dtype=mx.float32));mx.eval(values)
                return {'scores':values[0,:len(positions)].tolist(),'actualBackbonePythonForwards':counter.count}
            except Exception as failure:
                raise f.evaluation.ForwardFailure(str(failure),counter.count if counter is not None else 0) from failure
        def close(self):
            nonlocal model
            model=None;mx.clear_cache()
    return Runtime()
