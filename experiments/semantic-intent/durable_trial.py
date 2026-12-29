"""Sealed full-state research workers; no model import or execution on import."""
import argparse
import copy
import json
from pathlib import Path
import sys
import time
import context_probe as probe
import durable_training as core
import shared_resource_guard as guard
import training_state as state

VERSION='durable-semantic-trial.v1'
HERE=Path(__file__).resolve().parent
HORIZONS=[3000,4500,6000]
ROLES={'candidate':HORIZONS,'original':[50],'part':[25],'resume':[50]}
LOCAL=['durable_trial.py','durable_training.py','training_state.py','shared_resource_guard.py','context_probe.py','context_profiles.py','domain.py','dataset.py','protocol.py','training.py']


def validate_declared_rate(cfg,manifest):
    if not isinstance(cfg,dict) or type(cfg.get('updates')) is not int or cfg['updates']!=3000:raise ValueError('Declared3000 parent horizon required')
    optimizer=cfg.get('optimizer');rate=optimizer.get('learningRate') if isinstance(optimizer,dict) else None
    if type(rate) is not float or rate not in [.0001,.0002]:raise ValueError('Declared finite control rate required')
    if isinstance(manifest,dict) and (manifest.get('version')=='public-ontology-contrast.v1'
            or manifest.get('variant') in ['ontology-contrast-control','ontology-contrast-grid']):
        cached=sys.modules.get('ontology_contrast')
        if cached is not None and Path(getattr(cached,'__file__','')).resolve()!=HERE/'ontology_contrast.py':
            raise RuntimeError('Conflicting cached ontology validator; fresh process required')
        import ontology_contrast
        ontology_contrast.validate_manifest(manifest)
        if rate!=.0001:raise ValueError('Ontology data requires declared rate0.0001')
        return
    if rate==.0002:return
    if not isinstance(manifest,dict):raise ValueError('Exact additive retained-rate declaration required')
    partitions=manifest.get('partitions');training=partitions.get('training') if isinstance(partitions,dict) else None
    rows=training.get('rows') if isinstance(training,dict) else None
    if (manifest.get('version')!='public-additive-binding.v1' or manifest.get('variant')!='additive-binding'
            or type(rows) is not int or rows!=15000):raise ValueError('Exact additive retained-rate declaration required')


def parent_study(path,seal):
    if state.sha(path)!=seal:raise ValueError('Immutable reviewed parent study required')
    parent=probe.read(path)
    if parent.get('version')!='public-language-trial.v1' or parent.get('qualified') is not False or parent.get('resourceMode')!='shared':raise ValueError('Unqualified shared parent required')
    sources=parent.get('sources')
    if not isinstance(sources,dict) or not sources or any(state.sha(p)!=s for p,s in sources.items()):raise RuntimeError('Parent source drift before imports')
    legacy=probe.legacy_study(parent['legacyStudy'],parent['legacySha256'])
    f,_=probe.dependencies(legacy,HERE/'context_profiles.py')
    cfg=parent['config']
    manifest=Path(parent['corpus'])/'manifest.json'
    if state.sha(manifest)!=parent['corpusManifestSha256']:raise RuntimeError('Corpus manifest drift')
    validate_declared_rate(cfg,probe.read(manifest))
    ad=admission(parent,f,'metadata-only-not-resource-authority')
    f.training.verify_admission(cfg,ad)
    f.evaluation.verify(f.extended_training_config(legacy['originalConfig']),f.development_admission(f.extended_training_config(legacy['originalConfig']),parent['baseFiles'],parent['control'],{'id':'metadata-only-not-resource-authority'}),parent['control'])
    return parent,f


def admission(parent,f,resource_id):
    cfg=parent['config']
    return {'purpose':'public-semantic-factor-pilot','resourceAdmissionId':resource_id,'sourceDigest':f.protocol.digest(cfg['sourceFiles']),'configDigest':f.protocol.digest(cfg),'dataDigest':f.protocol.digest(cfg['dataFiles']),'baseFiles':parent['baseFiles']}


def construct(path,seal):
    parent,f=parent_study(path,seal)
    sources={**parent['sources'],**{str(HERE/n):state.sha(HERE/n) for n in LOCAL}}
    return {'version':VERSION,'parent':str(Path(path).resolve()),'parentSha256':seal,'sources':sources,'horizons':HORIZONS[:],'resourceMode':'shared','qualified':False},parent,f


def prepare(path,seal,destination):
    dest=Path(destination)
    if dest.exists() or dest.is_symlink():raise FileExistsError('New immutable outer study required')
    outer,parent,_=construct(path,seal)
    protected=[Path(parent['config'][k]).resolve() for k in ['dataRoot','base']]+[Path(p).resolve().parent for p in outer['sources']]
    if any(p==dest.resolve() or p in dest.resolve().parents for p in protected):raise ValueError('Protect source and model inventories')
    dest.mkdir(parents=True,exist_ok=False,mode=0o700);core.write(dest/'study.json',outer);return outer


def verify(outer):
    if not isinstance(outer,dict) or outer.get('version')!=VERSION or outer.get('qualified') is not False or outer.get('horizons')!=HORIZONS or outer.get('resourceMode')!='shared':raise ValueError('Exact unqualified continuation plan required')
    # Verify outer sources before importing any frozen runtime or inspecting state tensors.
    sealed=outer.get('sources')
    if not isinstance(sealed,dict) or not sealed or any(state.sha(p)!=s for p,s in sealed.items()):raise RuntimeError('Complete source closure drift')
    rebuilt,parent,f=construct(outer['parent'],outer['parentSha256'])
    if outer!=rebuilt:raise RuntimeError('Outer study/config identity drift')
    return parent,f


def role_check(role,steps,resume):
    if role not in ROLES or type(steps) is not int or steps not in ROLES[role]:raise ValueError('Predeclared role and fixed horizon required')
    if role=='resume' and resume is None:raise ValueError('Compatibility continuation requires full state')
    if role in ['original','part'] and resume is not None:raise ValueError('Fresh compatibility control required')
    if role=='candidate' and steps!=3000 and resume is None:raise ValueError('Candidate must follow declared full-state horizons')


def check_resume(outer,role,steps,resume,*,verifier=None):
    if resume is None:return
    path,seal,allowed=resume
    if state.sha(Path(path)/'manifest.json')!=seal:raise ValueError('Bound full-state snapshot required')
    meta=probe.read(Path(path)/'metadata.json');target=meta['target'];step=meta['step']
    if role=='resume' and (target!=25 or step!=25):raise ValueError('Exact25 compatibility prefix required')
    if role=='candidate':
        previous=Path(allowed).resolve().parent
        if step<target:
            receipt=probe.read(previous/'train-execution.json')
            if (target!=steps or receipt.get('updates')!=target or receipt.get('role')!='candidate' or receipt.get('status') not in ['stopped','failed']
                    or receipt.get('cleanupSucceeded') is not True or receipt.get('outerStudySha256')!=state.digest(outer)):raise ValueError('Exact interrupted target and owned cleanup required')
            return
        if steps==3000:raise ValueError('Completed horizon cannot restart as partial')
        expected=HORIZONS[HORIZONS.index(steps)-1]
        if target!=expected or step!=expected:raise ValueError('Exact previous completed horizon required')
        previous=Path(allowed).resolve().parent
        receipt=probe.read(previous/'train-execution.json')
        summary=probe.read(previous/'evaluate-padded/summary.json')
        if receipt.get('status')!='finished' or not receipt.get('cleanupSucceeded') or not receipt.get('sourceIntegrityAfter') or receipt.get('outerStudySha256')!=state.digest(outer):raise ValueError('Prior owned cleanup/source receipt required')
        if summary.get('rows')!=3000 or summary.get('completeDevelopment') is not True or summary.get('sourceIntegrityAfter') is not True or summary.get('qualified') is not False:raise ValueError('Full prior evaluation required')
        evaluated=probe.read(previous/'evaluate-padded-execution.json')
        if any(evaluated.get(k)!=v for k,v in {'status':'finished','exitCode':0,'sourceIntegrityAfter':True,'cleanupSucceeded':True}.items()):raise ValueError('Full prior scoring guard required')
        raw_path=previous/'evaluate-padded/raw.jsonl'
        if state.sha(raw_path)!=summary.get('rawSha256') or summary.get('checkpointWeightsSha256')!=probe.read(previous/'train/checkpoint-metadata.json')['modelSha256']:raise ValueError('Prior raw/model identity changed')
        parent,f=(verifier or verify)(outer);source=f.training.read_rows(Path(parent['corpus'])/'development.jsonl');raw=f.training.read_rows(raw_path)
        if len(source)!=3000 or len(raw)!=3000 or len({r['id'] for r in raw})!=3000 or any(any(a.get(k)!=b[k] for k in ['id','packet','goldFields','goldIntent']) for a,b in zip(raw,source)):raise ValueError('Original full evaluation population required')
        if sum(r['exactIR'] for r in raw)!=summary.get('exactIR') or sum(r['timedOut'] for r in raw)!=summary.get('lateRows') or sum(r['error'] is not None for r in raw)!=summary.get('errorRows'):raise ValueError('Prior counters differ from raw')
        if summary.get('exactIR')==3000 and summary.get('lateRows')==0 and summary.get('errorRows')==0:raise ValueError('No further known-population improvement needed')


def compare_compatibility(outer,original,part,resumed,destination,*,verifier=None,reference_role='original'):
    if reference_role not in ['original','reference']:raise ValueError('Declared compatibility reference required')
    (verifier or verify)(outer);roots=[Path(p) for p in [original,part,resumed]];results=[]
    for root,role,steps in zip(roots,[reference_role,'part','resume'],[50,25,50]):
        receipt=probe.read(root/'train-execution.json');result=probe.read(root/'result.json')
        if (receipt.get('status')!='finished' or receipt.get('exitCode')!=0 or receipt.get('cleanupSucceeded') is not True
                or receipt.get('sourceIntegrityAfter') is not True or receipt.get('outerStudySha256')!=state.digest(outer)
                or receipt.get('role')!=role or receipt.get('updates')!=steps):raise ValueError('Complete serial compatibility workers required')
        snap=state._path(result['snapshotPath'],root/'states')
        manifest=probe.read(snap/'manifest.json')
        if (state.sha(snap/'manifest.json')!=result['snapshotSha256'] or set(p.name for p in snap.iterdir())!=state.FILES
                or manifest.get('version')!=state.VERSION or set(manifest.get('files',{}))!=state.FILES-{'manifest.json'}
                or any(p.is_symlink() or not p.is_file() for p in snap.iterdir())
                or any(state.sha(snap/n)!=v for n,v in manifest['files'].items())):raise ValueError('Bound complete compatibility state required')
        meta=probe.read(snap/'metadata.json')
        if meta['step']!=steps or meta['target']!=steps or meta['contract']['outerSourceDigest']!=state.digest(outer):raise ValueError('Compatibility cursor/source drift')
        results.append((root,snap,meta,result))
    a,b=results[0],results[2]
    if a[2]['contract']!=b[2]['contract'] or a[2]['parameterKeys']!=b[2]['parameterKeys'] or a[2]['tensorSpecs']!=b[2]['tensorSpecs']:raise ValueError('Compatibility structure mismatch')
    if state.sha(a[1]/'state.safetensors')!=state.sha(b[1]/'state.safetensors') or a[3]['modelSha256']!=b[3]['modelSha256']:raise ValueError('Parameters, moments or PRNG differ')
    journals=[probe.read(r/'train/batch-plan.json') for r in roots]
    updates=[list(map(json.loads,(r/'train/updates.jsonl').read_text().splitlines())) for r in roots]
    if journals[0]!=journals[2] or journals[0][:25]!=journals[1]:raise ValueError('Compatibility batch plan differs')
    keys=['update','rowIds','loss','actualBackbonePythonForwards']
    for expected,current in [(updates[0],updates[2]),(updates[0][:25],updates[1])]:
        if len(expected)!=len(current) or any(any(x[k]!=y[k] for k in keys) or x['actualBackbonePythonForwards']!=1 for x,y in zip(expected,current)):raise ValueError('Loss/batch/forward trajectory differs')
    if (results[1][3]['newUpdates'],results[2][3]['newUpdates'],results[2][3]['historicalUpdates'])!=(25,25,25):raise ValueError('Physical compute provenance differs')
    proof={'version':'exact-training-parity.v1','outerStudySha256':state.digest(outer),'passed':True,'independentSamples':0,'qualified':False,
           'workers':[{'path':str(r.resolve()),'receiptSha256':state.sha(r/'train-execution.json'),'resultSha256':state.sha(r/'result.json')} for r in roots],
           'comparedUpdates':50,'stateSha256':state.sha(a[1]/'state.safetensors'),'modelSha256':a[3]['modelSha256']}
    if reference_role=='reference':proof['referencePolicy']='profiled-loop-uninterrupted'
    core.write(destination,proof);return proof


def require_parity(outer,proof):
    if not isinstance(proof,(list,tuple)) or len(proof)!=2 or state.sha(proof[0])!=proof[1]:raise ValueError('Bound real compatibility proof required')
    value=probe.read(proof[0])
    if value.get('version')!='exact-training-parity.v1' or value.get('passed') is not True or value.get('qualified') is not False or value.get('outerStudySha256')!=state.digest(outer) or value.get('comparedUpdates')!=50 or value.get('independentSamples')!=0:raise ValueError('Exact non-qualifying compatibility proof required')
    if len(value.get('workers',[]))!=3:raise ValueError('All compatibility receipts required')
    for worker in value['workers']:
        root=Path(worker['path'])
        if state.sha(root/'train-execution.json')!=worker['receiptSha256'] or state.sha(root/'result.json')!=worker['resultSha256']:raise ValueError('Compatibility evidence drift')


def worker(outer,destination,role,steps,budget,resume=None,parity=None):
    role_check(role,steps,resume);guard.validate_budget(budget,time.time()*1000,4500000 if role=='candidate' else 600000)
    parent,f=verify(outer);check_resume(outer,role,steps,resume)
    if role=='candidate':require_parity(outer,parity)
    dest=Path(destination);dest.mkdir(parents=True,exist_ok=True,mode=0o700)
    stage=copy.deepcopy(parent);stage['config']['updates']=steps;stage['trainingUpdates']=steps
    cfg=stage['config'];ad=admission(stage,f,budget['id']);digest=state.digest(outer)
    core.write(dest/'study.json',stage)
    if role=='original':result=core.original_with_state(f,cfg,ad,dest/'train',dest/'states',digest)
    else:
        loader=None
        if role=='resume':
            def loader(*args):
                engine=core.MLXEngine(*args)
                # Compatibility-only probe: restoration must replace a perturbed PRNG.
                engine.mx.eval(engine.mx.random.uniform(shape=(1,)));return engine
        result=core.train_stage(f,cfg,ad,dest/'train',dest/'states',digest,loader=loader,resume=resume,interval=1000 if role=='candidate' else 25)
    verify(outer);core.write(dest/'result.json',result);return result


def execute(path,seal,destination,role,steps,budget,resume=None,parity=None):
    if state.sha(path)!=seal:raise ValueError('Immutable worker study binding required')
    role_check(role,steps,resume);outer=probe.read(path);parent,f=verify(outer);check_resume(outer,role,steps,resume)
    if role=='candidate':require_parity(outer,parity)
    limit=4500000 if role=='candidate' else 600000;guard.validate_budget(budget,time.time()*1000,limit)
    dest=Path(destination)
    if dest.exists() or dest.is_symlink():raise FileExistsError('Preserve all executions')
    protected=[Path(parent['config'][k]).resolve() for k in ['dataRoot','base']]+[Path(p).resolve().parent for p in outer['sources']]
    if any(p==dest.resolve() or p in dest.resolve().parents for p in protected):raise ValueError('Output cannot alter inputs')
    dest.mkdir(parents=True,exist_ok=False,mode=0o700);core.write(dest/'run-budget.json',budget)
    command=[sys.executable,str(HERE/'durable_trial.py'),'worker','--study',str(Path(path).resolve()),'--expected-sha',seal,'--destination',str(dest.resolve()),'--role',role,'--updates',str(steps),'--budget',str(dest.resolve()/'run-budget.json')]
    if resume:command+=['--resume',json.dumps([str(x) for x in resume])]
    if parity:command+=['--parity',json.dumps([str(x) for x in parity])]
    core.write(dest/'admission.json',{'outerStudySha256':state.digest(outer),'studyFileSha256':seal,'role':role,'updates':steps,'resume':list(map(str,resume)) if resume else None,'parity':list(map(str,parity)) if parity else None,'qualified':False})
    try:
        with (dest/'resources.jsonl').open('x') as stream:
            (dest/'resources.jsonl').chmod(0o600)
            def observe(event):stream.write(state.canonical(event)+'\n');stream.flush()
            result=guard.run_guarded(command,budget,outer['sources'],f.verify_sources,f.stop_owned,f.inventory,observe=observe,budget_limit_ms=limit)
        verify(outer)
    except KeyboardInterrupt:result={'status':'stopped','reason':'operator-interrupted','qualified':False}
    except Exception as error:result={'status':'failed','reason':'outer-integrity:'+type(error).__name__,'qualified':False}
    result.update(outerStudySha256=state.digest(outer),role=role,updates=steps,qualified=False)
    core.write(dest/'train-execution.json',result);return result


def main():
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['prepare','run','worker','compare'])
    for key in ['parent','parent-sha','study','expected-sha','destination','budget','resume','parity','original','part','resumed']:p.add_argument('--'+key)
    p.add_argument('--role',choices=list(ROLES));p.add_argument('--updates',type=int)
    a=p.parse_args()
    if a.phase=='prepare':
        if not all([a.parent,a.parent_sha,a.destination]):p.error('Immutable parent and new destination required')
        result=prepare(a.parent,a.parent_sha,a.destination)
    elif a.phase=='compare':
        if not all([a.study,a.expected_sha,a.original,a.part,a.resumed,a.destination]) or state.sha(a.study)!=a.expected_sha:p.error('All sealed compatibility evidence required')
        result=compare_compatibility(probe.read(a.study),a.original,a.part,a.resumed,a.destination)
    else:
        if not all([a.study,a.expected_sha,a.destination,a.budget,a.role,a.updates]):p.error('All sealed worker bindings required')
        if state.sha(a.study)!=a.expected_sha:p.error('Study digest mismatch')
        resume=json.loads(a.resume) if a.resume else None;parity=json.loads(a.parity) if a.parity else None
        if a.phase=='worker':result=worker(probe.read(a.study),a.destination,a.role,a.updates,probe.read(a.budget),resume,parity)
        else:result=execute(a.study,a.expected_sha,a.destination,a.role,a.updates,probe.read(a.budget),resume,parity)
    print(json.dumps(result))
    if result.get('status') in ['failed','stopped']:raise SystemExit(1)

if __name__=='__main__':main()
