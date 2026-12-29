"""Static protocol-role encoding, not a player-language resolver or answer selector."""
import importlib.util
import hashlib
import json
from pathlib import Path
import re
import types
import durable_training as core
import literal_index
import field_heads
import optimizer_schedule
import literal_features

PROFILE='field-context.v1'
VALUE_QUERY='field-value-query.v1'
HYBRID='literal-hybrid-query.v1'
EXACT_VALUES='literal-exact-values.v1'
EXACT_VALUES_CONTRACT=('Treat each supplied resource name as a distinct identity. Described properties '
                       'do not make that name an alias of another resource. Preserve an explicitly '
                       'requested integer strength exactly.\n')
SUPPORTED=(PROFILE,literal_index.VERSION,literal_index.ONLY,VALUE_QUERY,field_heads.PROFILE,HYBRID,optimizer_schedule.PROFILE,literal_features.PROFILE,EXACT_VALUES)


def roles():
    path=Path(__file__).with_name('context_profiles.py')
    spec=importlib.util.spec_from_file_location('verified_training_role_definitions',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def declaration(profile_id=PROFILE):
    base=roles().declaration(PROFILE)
    if profile_id==PROFILE:return base
    if profile_id in [literal_index.VERSION,literal_index.ONLY]:return literal_index.declaration(base,profile_id)
    if profile_id==EXACT_VALUES:
        spec=literal_index.declaration(base,literal_index.ONLY);text=EXACT_VALUES_CONTRACT+spec['text']
        return {**spec,'id':EXACT_VALUES,'text':text,'textSha256':hashlib.sha256(text.encode()).hexdigest(),
                'semanticContractPolicy':'distinct-resource-identity-exact-integers.v1'}
    if profile_id==HYBRID:
        return {**literal_index.declaration(base,literal_index.ONLY),'id':HYBRID,
                'queryPolicy':'fixed-strength-forbidden-values.v1','valueQueryFields':['strength','forbidden']}
    if profile_id==optimizer_schedule.PROFILE:
        return {**literal_index.declaration(base,literal_index.ONLY),'id':profile_id,
                'trainingSchedule':optimizer_schedule.declaration()}
    if profile_id==literal_features.PROFILE:
        return {**literal_index.declaration(base,literal_index.ONLY),'id':profile_id,
                'architecture':literal_features.architecture()}
    if profile_id==VALUE_QUERY:return {'id':VALUE_QUERY,'text':'','textSha256':hashlib.sha256(b'').hexdigest(),'queryPolicy':'field-equals-value.v1'}
    if profile_id==field_heads.PROFILE:return field_heads.declaration([g['id'] for g in roles().domain.groups()])
    raise ValueError('Unknown source-bound input profile')


def validate(value):
    if not isinstance(value,dict) or value!=declaration(value.get('id')):raise ValueError('Exact source-bound field-role declaration required')
    if value['id']==literal_features.PROFILE:literal_features.validate_architecture(value['architecture'])
    return value


class TokenizerView:
    def __init__(self,delegate,spec):
        self.delegate=delegate;self.spec=validate(spec);self.fields={g['id'] for g in roles().domain.groups()}
    def __getattr__(self,name):return getattr(self.delegate,name)
    def encode(self,text,**kwargs):
        if not isinstance(text,str) or not text:raise ValueError('Complete protocol segment required')
        query=re.fullmatch(r'\nField ([^:\n]+): ([\s\S]+)\. Correct\?',text)
        if query:
            if query[1] not in self.fields:raise ValueError('Unsupported semantic field')
            direct=(self.spec['id']==VALUE_QUERY or
                    self.spec['id']==HYBRID and query[1] in self.spec['valueQueryFields'])
            encoded=f'\n{query[1]}={query[2]}' if direct else text
        else:
            try:body=json.loads(text[text.index('{'):])
            except (ValueError,TypeError) as error:raise ValueError('Original structured context required') from error
            if not isinstance(body,dict) or set(body)!={'vocabulary','characterContext','originalRequest'}:raise ValueError('Complete original context schema required')
            encoded=(literal_index.encode_context(text,body,self.spec,[c for g in roles().domain.groups() for c in g['choices']])
                     if self.spec['id'] in [literal_index.VERSION,literal_index.ONLY,HYBRID,optimizer_schedule.PROFILE,literal_features.PROFILE,EXACT_VALUES] else self.spec['text']+text)
        return self.delegate.encode(encoded,**kwargs)


def factory_for(f,cfg):
    spec=importlib.util.spec_from_file_location('unchanged_profile_training_factory',f.training.FACTORY)
    original=importlib.util.module_from_spec(spec);spec.loader.exec_module(original)
    def build(*args):
        model,tokenizer=original.build_scorer(*args)
        if cfg['inputProfile']['id']==field_heads.PROFILE:
            model=field_heads.build_model(model,cfg['inputProfile']['architecture']['fields'])
        elif cfg['inputProfile']['id']==literal_features.PROFILE:
            model=literal_features.build_model(model,cfg['inputProfile']['architecture'])
        return model,TokenizerView(tokenizer,cfg['inputProfile'])
    return types.SimpleNamespace(build_scorer=build)


class ProfileEngine(core.MLXEngine):
    def __init__(self,f,cfg,ad):
        f.training.verify_admission(cfg,ad);spec=validate(cfg.get('inputProfile'))
        self.typed_spec=spec if spec['id']==field_heads.PROFILE else None
        self.geometry_spec=spec if spec['id'] in [field_heads.PROFILE,literal_features.PROFILE] else None
        training=f
        if self.typed_spec:training=field_heads.training_view(f,spec['architecture']['fields'])
        elif spec['id']==optimizer_schedule.PROFILE:training=optimizer_schedule.training_view(f,spec['trainingSchedule'])
        elif spec['id']==literal_features.PROFILE:training=literal_features.training_view(f)
        super().__init__(training,cfg,ad,factory_loader=lambda:factory_for(f,cfg))
        if self.geometry_spec:
            try:field_heads.validate_counts(self.parameters,None,self.geometry_spec,parameters_only=True)
            except BaseException:self.close();raise
    def update(self,indices,step):
        result=super().update(indices,step)
        if self.geometry_spec:
            try:field_heads.validate_counts(self.parameters,self.moment_tensors,self.geometry_spec)
            except ValueError as failure:
                count=result.get('actualBackbonePythonForwards')
                error=ValueError(f'{failure}; uncommitted update; actualBackbonePythonForwards={count}')
                error.actualBackbonePythonForwards=count;error.uncommittedUpdate=True
                raise error from failure
        return result


def runtime(f,cfg,ad,checkpoint,meta):
    spec=validate(cfg.get('inputProfile'))
    if spec['id']==literal_features.PROFILE:
        factory_ad={k:ad[k] for k in ['sourceDigest','dataDigest','resourceAdmissionId']}
        return literal_features.runtime(f,cfg,ad,checkpoint,meta,
                                        lambda:factory_for(f,cfg).build_scorer(cfg['variant'],factory_ad,cfg['base'],cfg['seed']))
    if spec['id']==field_heads.PROFILE:
        factory_ad={k:ad[k] for k in ['sourceDigest','dataDigest','resourceAdmissionId']}
        return field_heads.runtime(f,cfg,ad,checkpoint,meta,
                                   lambda:factory_for(f,cfg).build_scorer(cfg['variant'],factory_ad,cfg['base'],cfg['seed']))
    result=f.load_runtime(cfg,ad,checkpoint,meta)
    try:result.tokenizer=TokenizerView(result.tokenizer,cfg['inputProfile']);return result
    except BaseException:result.close();raise
