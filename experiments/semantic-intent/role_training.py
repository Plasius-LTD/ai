"""Source-bound training/inference with the same existing field-role declaration."""
import argparse
import copy
import importlib.util
import json
from pathlib import Path
import sys
import time
import context_probe as probe
import durable_trial as base
import durable_training as core
import role_profile as profile
import shared_resource_guard as guard
import training_state as state
import field_heads
import literal_features

VERSION='matched-role-training.v1'
REFERENCE_POLICY='profiled-loop-uninterrupted'
HERE=Path(__file__).resolve().parent
LOCAL=['role_training.py','role_profile.py','literal_index.py','field_heads.py','optimizer_schedule.py','literal_features.py','durable_trial.py','durable_training.py','training_state.py','context_probe.py','context_profiles.py','shared_resource_guard.py','bucket_probe.py','domain.py','dataset.py','protocol.py','training.py']


def check_fresh_origins():
    for name in ['role_training','fresh_role_training','language_trial','ontology_contrast','language_coverage','retained_coverage','binding_curriculum','additive_binding','context_profiles']:
        cached=sys.modules.get(name)
        if cached is not None and Path(getattr(cached,'__file__','')).resolve()!=HERE/(name+'.py'):
            raise RuntimeError('Conflicting cached fresh-plan module; fresh process required')


def verify_fresh_sources(study):
    sealed=study.get('sources')
    required=[str(HERE/name) for name in LOCAL+['fresh_role_training.py','language_trial.py','language_coverage.py','ontology_contrast.py']]
    if (not isinstance(sealed,dict) or not sealed or any(path not in sealed for path in required)
            or any(state.sha(path)!=seal for path,seal in sealed.items())):
        raise RuntimeError('Complete fresh-plan constructor and current verifier source hashes required')
    check_fresh_origins()


def construct(parent_path,parent_sha,input_profile=profile.PROFILE):
    if state.sha(parent_path)!=parent_sha:raise ValueError('Immutable completed G-control required')
    parent=probe.read(parent_path)
    if (parent.get('version')!='public-language-trial.v1' or parent.get('qualified') is not False or parent.get('resourceMode')!='shared'
            or parent.get('trainingUpdates')!=6000 or not isinstance(parent.get('sources'),dict) or not parent['sources']
            or any(state.sha(p)!=h for p,h in parent['sources'].items())):raise RuntimeError('Complete original control source required before imports')
    legacy=probe.legacy_study(parent['legacyStudy'],parent['legacySha256']);f,_=probe.dependencies(legacy,HERE/'context_profiles.py')
    cfg=parent['config']
    if cfg['updates']!=6000 or cfg['optimizer']['learningRate']!=.0001 or 'inputProfile' in cfg:raise ValueError('Declared unprofiled6000 rate0.0001 control required')
    checkpoint=Path(parent_path).resolve().parent/'train'
    ad=f.development_admission(cfg,parent['baseFiles'],checkpoint,{'id':'metadata-only-not-resource-authority'});f.evaluation.verify(cfg,ad,checkpoint)
    s={'version':VERSION,'parent':str(Path(parent_path).resolve()),'parentSha256':parent_sha,'inputProfile':profile.declaration(input_profile),
       'sources':{**parent['sources'],**{str(HERE/n):state.sha(HERE/n) for n in LOCAL}},'horizons':[3000,4500,6000],
       'referencePolicy':REFERENCE_POLICY,'resourceMode':'shared','qualified':False}
    return s,parent,f


def prepare(parent_path,parent_sha,destination,*,input_profile=profile.PROFILE):
    dest=Path(destination)
    if dest.exists() or dest.is_symlink():raise FileExistsError('New immutable matched-profile study required')
    s,parent,_=construct(parent_path,parent_sha,input_profile)
    protected=[Path(parent['config'][k]).resolve() for k in ['dataRoot','base']]+[Path(p).resolve().parent for p in s['sources']]+[Path(parent_path).resolve().parent]
    if any(p==dest.resolve() or p in dest.resolve().parents for p in protected):raise ValueError('Cannot alter source/data/base/control')
    dest.mkdir(parents=True,exist_ok=False,mode=0o700);core.write(dest/'study.json',s);return s


def verify(study):
    if isinstance(study,dict) and study.get('version')=='fresh-data-role-training.v1':
        verify_fresh_sources(study)
        spec=importlib.util.spec_from_file_location('source_bound_fresh_role_training',HERE/'fresh_role_training.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        return module.verify(study)
    if (not isinstance(study,dict) or study.get('version')!=VERSION or study.get('qualified') is not False or study.get('resourceMode')!='shared'
            or study.get('horizons')!=[3000,4500,6000] or study.get('referencePolicy')!=REFERENCE_POLICY):raise ValueError('Exact profiled training plan required')
    sealed=study.get('sources')
    if not isinstance(sealed,dict) or not sealed or any(state.sha(p)!=h for p,h in sealed.items()):raise RuntimeError('Full profile source closure drift')
    # Definition loading imports domain modules. Admit the frozen dependency
    # origins first; full profile validation follows through construct/equality.
    spec=study.get('inputProfile')
    if not isinstance(spec,dict) or not isinstance(spec.get('id'),str) or spec['id'] not in profile.SUPPORTED:raise ValueError('Known source-bound profile identifier required')
    current,parent,f=construct(study['parent'],study['parentSha256'],spec['id'])
    if study!=current:raise RuntimeError('Profile/control/data/base/config identity drift')
    return parent,f


def role_check(role,steps,resume):
    if role=='reference':
        if type(steps) is not int or steps!=50 or resume is not None:raise ValueError('Fresh profiled-loop50 reference required')
    elif role in ['candidate','part','resume']:base.role_check(role,steps,resume)
    else:raise ValueError('Explicit profiled reference or candidate role required')


def require_parity(study,proof):
    base.require_parity(study,proof)
    if probe.read(proof[0]).get('referencePolicy')!=REFERENCE_POLICY:raise ValueError('Profiled-loop reference parity required')


def worker(study,destination,role,steps,budget,resume=None,parity=None):
    role_check(role,steps,resume);guard.validate_budget(budget,time.time()*1000,4500000 if role=='candidate' else 600000)
    parent,f=verify(study);base.check_resume(study,role,steps,resume,verifier=verify)
    if role=='candidate':require_parity(study,parity)
    dest=Path(destination);dest.mkdir(parents=True,exist_ok=True,mode=0o700)
    cfg={**copy.deepcopy(parent['config']),'updates':steps,'inputProfile':study['inputProfile']}
    ad=base.admission({'config':cfg,'baseFiles':parent['baseFiles']},f,budget['id'])
    core.write(dest/'stage.json',{'config':cfg,'outerStudySha256':state.digest(study),'referencePolicy':REFERENCE_POLICY,'qualified':False})
    loader=profile.ProfileEngine
    if role=='resume':
        def loader(*args):
            engine=profile.ProfileEngine(*args);engine.mx.eval(engine.mx.random.uniform(shape=(1,)));return engine
    result=core.train_stage(f,cfg,ad,dest/'train',dest/'states',state.digest(study),loader=loader,resume=resume,interval=1000 if role=='candidate' else 25)
    verify(study);core.write(dest/'result.json',result);return result


def evaluate(study,stage,budget,loader=None):
    guard.validate_budget(budget,time.time()*1000,1200000);parent,f=verify(study);import bucket_probe
    stage=Path(stage);cfg=probe.read(stage/'stage.json')['config'];checkpoint=stage/'train'
    if cfg!={**parent['config'],'updates':cfg['updates'],'inputProfile':study['inputProfile']} or cfg['updates'] not in [3000,4500,6000]:raise ValueError('Exact completed profiled-stage configuration required')
    ad=f.development_admission(cfg,parent['baseFiles'],checkpoint,budget);meta=f.evaluation.verify(cfg,ad,checkpoint)
    if meta.get('outerSourceDigest')!=state.digest(study):raise ValueError('Profile training source identity differs')
    receipt=probe.read(stage/'train-execution.json')
    if any(receipt.get(k)!=v for k,v in {'status':'finished','exitCode':0,'sourceIntegrityAfter':True,'cleanupSucceeded':True}.items()):raise ValueError('Completed owned training guard required')
    dest=stage/'evaluate-padded';dest.mkdir(parents=True,exist_ok=False,mode=0o700);core.write(dest/'admission.json',ad)
    runtime=None;written=0;accounting={}
    try:
        started=time.perf_counter();runtime=(loader or profile.runtime)(f,cfg,ad,checkpoint,meta);load_ms=(time.perf_counter()-started)*1000
        rows=f.training.read_rows(Path(cfg['dataRoot'])/'development.jsonl')
        if len(rows)!=3000:raise ValueError('Every original public request required')
        def forward(packed):
            accounting.clear();new=bucket_probe.padded(packed,32,cfg['maxTokens'])
            accounting.update(encodedTokens=len(packed['tokens']),paddingTokens=len(new['tokens'])-len(packed['tokens']),processedTokens=None,profiledInputTokenSha256=f.protocol.digest(packed['tokens']))
            if study['inputProfile']['id']==field_heads.PROFILE:
                accounting.update(fieldRoutingIds=list(packed['fieldIds']),fieldRoutingGroups=copy.deepcopy(packed['fieldGroups']),fieldRoutingPolicy='group-id-metadata.v1')
            elif study['inputProfile']['id']==literal_features.PROFILE:
                accounting.update(literalFeatureFloat32Sha256=literal_features.fingerprint(packed['literalFeatures']),
                                  literalFeatureFloatCount=len(packed['literalFeatures'])*literal_features.WIDTH,
                                  literalFeaturePolicy=literal_features.POLICY)
            result=runtime.score(new,new['positions'])
            if result['actualBackbonePythonForwards']==1:accounting['processedTokens']=len(new['tokens'])
            return result
        with (dest/'raw.jsonl').open('x') as stream:
            def record(value):
                nonlocal written
                value.update(inputProfile=study['inputProfile']['id'],computeAccounting=dict(accounting));stream.write(f.protocol.canonical(value)+'\n');stream.flush();written+=1;accounting.clear()
            if study['inputProfile']['id']==field_heads.PROFILE:
                result=field_heads.routed_evaluation(f.evaluation.evaluate_rows,rows,runtime.tokenizer,forward,record,
                                                     study['inputProfile']['architecture']['fields'])
            elif study['inputProfile']['id']==literal_features.PROFILE:
                result=literal_features.featured_evaluation(f.evaluation.evaluate_rows,rows,runtime.tokenizer,forward,record)
            else:result=f.evaluation.evaluate_rows(rows,runtime.tokenizer,forward,record)
        verify(study);f.evaluation.verify(cfg,ad,checkpoint)
        result.update(completeDevelopment=written==3000,expectedDevelopmentRows=3000,inputProfile=study['inputProfile'],paddingBucket=32,
                      checkpointWeightsSha256=ad['checkpointWeightsSha256'],loadMs=load_ms,backend=runtime.backend,resourceMode='shared',exclusiveResourceClaim=False,
                      sourceIntegrityAfter=True,independentSamples=0,qualified=False,rawSha256=state.sha(dest/'raw.jsonl'))
        core.write(dest/'summary.json',result);return result
    finally:
        try:
            if runtime is not None:runtime.close()
        finally:core.write(dest/'completion.json',{'rowsWritten':written,'summaryWritten':(dest/'summary.json').exists(),'qualified':False})


def execute(path,seal,destination,phase,budget,role=None,steps=None,resume=None,parity=None):
    if state.sha(path)!=seal or phase not in ['train','evaluate-padded']:raise ValueError('Immutable matched-profile phase required')
    study=probe.read(path);parent,f=verify(study);dest=Path(destination)
    if phase=='train':
        role_check(role,steps,resume);base.check_resume(study,role,steps,resume,verifier=verify)
        if role=='candidate':require_parity(study,parity)
        if dest.exists() or dest.is_symlink():raise FileExistsError('New immutable profile execution required')
        protected=[Path(parent['config'][k]).resolve() for k in ['dataRoot','base']]+[Path(p).resolve().parent for p in study['sources']]
        if any(p==dest.resolve() or p in dest.resolve().parents for p in protected):raise ValueError('Protect profile/source/data/base')
        dest.mkdir(parents=True,exist_ok=False,mode=0o700)
    else:
        meta=probe.read(dest/'train/checkpoint-metadata.json')
        if meta.get('outerSourceDigest')!=state.digest(study):raise ValueError('Bound completed profile model required')
    limit=4500000 if phase=='train' and role=='candidate' else 1200000 if phase=='evaluate-padded' else 600000
    guard.validate_budget(budget,time.time()*1000,limit)
    receipt=dest/(phase+'-execution.json');resources=dest/(phase+'-resources.jsonl');bp=dest/(phase+'-budget.json')
    if any(p.exists() or p.is_symlink() for p in [receipt,resources,bp]):raise FileExistsError('Preserve every prior profile phase')
    core.write(bp,budget)
    if phase=='train':core.write(dest/'admission.json',{'outerStudySha256':state.digest(study),'role':role,'updates':steps,'resume':list(map(str,resume)) if resume else None,'parity':list(map(str,parity)) if parity else None,'inputProfile':study['inputProfile'],'qualified':False})
    command=[sys.executable,str(HERE/'role_training.py'),'worker' if phase=='train' else 'evaluate-worker','--study',str(Path(path).resolve()),'--expected-sha',seal,'--destination',str(dest.resolve()),'--budget',str(bp)]
    if phase=='train':command+=['--role',role,'--updates',str(steps)]
    if resume:command+=['--resume',json.dumps([str(x) for x in resume])]
    if parity:command+=['--parity',json.dumps([str(x) for x in parity])]
    core.write(receipt,{'status':'running','qualified':False})
    try:
        with resources.open('x') as stream:
            resources.chmod(0o600)
            def observe(value):stream.write(state.canonical(value)+'\n');stream.flush()
            result=guard.run_guarded(command,budget,study['sources'],f.verify_sources,f.stop_owned,f.inventory,observe=observe,budget_limit_ms=limit)
        verify(study)
    except KeyboardInterrupt:result={'status':'stopped','reason':'operator-interrupted','qualified':False}
    except Exception as error:result={'status':'failed','reason':'profile-integrity:'+type(error).__name__,'qualified':False}
    result.update(outerStudySha256=state.digest(study),role=role,updates=steps,qualified=False);probe.write(receipt,result);return result


def main():
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['prepare','run','worker','evaluate','evaluate-worker','compare'])
    for key in ['parent','parent-sha','study','expected-sha','destination','budget','resume','parity','reference','part','resumed']:p.add_argument('--'+key)
    p.add_argument('--role',choices=['reference','part','resume','candidate']);p.add_argument('--updates',type=int)
    p.add_argument('--input-profile',choices=profile.SUPPORTED);a=p.parse_args()
    if a.phase=='prepare':
        if not all([a.parent,a.parent_sha,a.destination]):p.error('Original immutable G-control and destination required')
        result=prepare(a.parent,a.parent_sha,a.destination,input_profile=a.input_profile or profile.PROFILE)
    else:
        if a.input_profile is not None:p.error('Choose input profile only during immutable preparation')
        if not all([a.study,a.expected_sha,a.destination]) or state.sha(a.study)!=a.expected_sha:p.error('Sealed profile study/hash and destination required')
        study=probe.read(a.study)
        if a.phase=='compare':
            if not all([a.reference,a.part,a.resumed]):p.error('All real profile compatibility workers required')
            result=base.compare_compatibility(study,a.reference,a.part,a.resumed,a.destination,verifier=verify,reference_role='reference')
        else:
            if not a.budget:p.error('Current bounded shared budget required')
            resume=json.loads(a.resume) if a.resume else None;parity=json.loads(a.parity) if a.parity else None;budget=probe.read(a.budget)
            if a.phase=='worker':result=worker(study,a.destination,a.role,a.updates,budget,resume,parity)
            elif a.phase=='evaluate-worker':result=evaluate(study,a.destination,budget)
            else:result=execute(a.study,a.expected_sha,a.destination,'train' if a.phase=='run' else 'evaluate-padded',budget,a.role,a.updates,resume,parity)
    print(json.dumps(result))
    if result.get('status') in ['stopped','failed']:raise SystemExit(1)

if __name__=='__main__':main()
