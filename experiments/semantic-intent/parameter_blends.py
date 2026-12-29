"""Sealed untrained parameter interventions on two verified completed models."""
import argparse
from collections import Counter
import importlib.util
import json
import math
from pathlib import Path
import sys
import time
import context_probe as probe
import shared_resource_guard as guard

HERE=Path(__file__).resolve().parent
VERSION='public-parameter-blends.v1'
PROFILES={'b75-f25':.25,'b50-f50':.5,'b25-f75':.75}
DATA_KEYS={'dataRoot','dataFiles','dataManifestDigest'}
sha=probe.sha
read=probe.read
write=probe.write


def inputs(legacy_path,legacy_sha,fstudy_path,fstudy_sha):
    legacy=probe.legacy_study(legacy_path,legacy_sha)
    if sha(fstudy_path)!=fstudy_sha:raise ValueError('Immutable completedF study required')
    fs=read(fstudy_path)
    if fs.get('version')!='public-language-trial.v1' or fs.get('qualified') is not False or fs.get('legacySha256')!=legacy_sha or not isinstance(fs.get('sources'),dict) or any(sha(p)!=h for p,h in fs['sources'].items()):
        raise RuntimeError('CompletedF source closure drift before imports')
    return legacy,fs


def closure(legacy,fs):
    sources={**legacy['sources'],**fs['sources']}
    for name in ['parameter_blends.py','context_probe.py','context_profiles.py','shared_resource_guard.py','domain.py','dataset.py','protocol.py','training.py']:
        sources[str(HERE/name)]=sha(HERE/name)
    return sources


def construct(legacy_path,legacy_sha,fstudy_path,fstudy_sha):
    legacy,fs=inputs(legacy_path,legacy_sha,fstudy_path,fstudy_sha)
    f,_=probe.dependencies(legacy,HERE/'context_profiles.py')
    b=f.extended_training_config(legacy['originalConfig']);fc=fs['config']
    if {k:v for k,v in b.items() if k not in DATA_KEYS}!={k:v for k,v in fc.items() if k not in DATA_KEYS} or b['dataFiles']['development.jsonl']!=fc['dataFiles']['development.jsonl'] or fs['baseFiles']!=legacy['originalAdmission']['baseFiles']:
        raise ValueError('Exact shared controls/base/development required; only training data may differ')
    roots=[Path(fs['control']).resolve(),Path(fstudy_path).resolve().parent/'train']
    components=[];metas=[]
    for label,cfg,root in zip(['B','F'],[b,fc],roots):
        ad=f.development_admission(cfg,fs['baseFiles'],root,{'id':'cpu-metadata-not-resource-authority'})
        meta=f.evaluation.verify(cfg,ad,root);metas.append(meta)
        components.append({'label':label,'root':str(root),'config':cfg,'metadataSha256':ad['checkpointMetadataSha256'],'weightsSha256':ad['checkpointWeightsSha256']})
    if components[0]['weightsSha256']!=fs['controlWeightsSha256'] or metas[0]['initialTrainableKeys']!=metas[1]['initialTrainableKeys'] or metas[0]['batchPlanDigest']!=metas[1]['batchPlanDigest']:
        raise ValueError('Bound control/parameter keys/batch schedule mismatch')
    rows=f.training.read_rows(Path(b['dataRoot'])/'development.jsonl')[:60]
    if Counter(r['constructionFamily'] for r in rows)!={k:10 for k in f.training.dataset.DEV_FAMILIES}:
        raise ValueError('Fixed first60 must contain ten of every public family')
    s={'version':VERSION,'legacyStudy':str(Path(legacy_path).resolve()),'legacySha256':legacy_sha,
       'fStudy':str(Path(fstudy_path).resolve()),'fStudySha256':fstudy_sha,'components':components,
       'baseFiles':fs['baseFiles'],'profiles':PROFILES.copy(),'rows':60,'sources':closure(legacy,fs),
       'resourceMode':'shared','qualified':False,'trainedComposition':False}
    return s,f,metas


def prepare(legacy_path,legacy_sha,fstudy_path,fstudy_sha,destination):
    dest=Path(destination)
    if dest.exists() or dest.is_symlink():raise FileExistsError('New immutable blend study required')
    s,_,_=construct(legacy_path,legacy_sha,fstudy_path,fstudy_sha)
    protected=[Path(c['root']) for c in s['components']]+[Path(c['config'][k]) for c in s['components'] for k in ['dataRoot','base']]
    if any(p==dest.resolve() or p in dest.resolve().parents for p in protected):raise ValueError('Output cannot alter component inventories')
    dest.mkdir(parents=True,exist_ok=False,mode=0o700);write(dest/'study.json',s);return s


def verify(study):
    if study.get('version')!=VERSION or study.get('qualified') is not False or study.get('trainedComposition') is not False or study.get('rows')!=60 or study.get('profiles')!=PROFILES:
        raise ValueError('Exact untrained profiles and fixed population required')
    legacy,fs=inputs(study['legacyStudy'],study['legacySha256'],study['fStudy'],study['fStudySha256'])
    if study.get('sources')!=closure(legacy,fs):raise RuntimeError('Complete outer closure drift before imports')
    current,f,metas=construct(study['legacyStudy'],study['legacySha256'],study['fStudy'],study['fStudySha256'])
    if current!=study:raise RuntimeError('Component/data/config/source drift')
    return f,metas


def interpolate(left,right,alpha,finite,mix):
    if type(alpha) not in (int,float) or not math.isfinite(alpha) or not 0<=alpha<=1 or not left or set(left)!=set(right):
        raise ValueError('Finite interpolation and exact nonempty keys required')
    result={}
    for key,a in left.items():
        b=right[key]
        if a.shape!=b.shape or a.dtype!=b.dtype or not finite(a) or not finite(b):raise ValueError('Component shape/dtype/finite mismatch')
        value=a if alpha==0 else b if alpha==1 else mix(a,b,alpha)
        if value.shape!=a.shape or value.dtype!=a.dtype or not finite(value):raise ValueError('Invalid interpolated tensor')
        result[key]=value
    return result


def load_runtime(study,arm,budget,f,metas):
    cfg=study['components'][0]['config']
    spec=importlib.util.spec_from_file_location('audited_blend_architecture',f.training.FACTORY)
    factory=importlib.util.module_from_spec(spec);spec.loader.exec_module(factory)
    import mlx.core as mx
    from mlx.utils import tree_flatten
    model=None
    try:
        ad={'sourceDigest':f.protocol.digest(study['sources']),'dataDigest':f.protocol.digest([c['config']['dataFiles'] for c in study['components']]),'resourceAdmissionId':budget['id']}
        model,tokenizer=factory.build_scorer(cfg['variant'],ad,cfg['base'],cfg['seed'])
        expected=dict(tree_flatten(model.trainable_parameters()));weights=[]
        finite=lambda x:bool(mx.all(mx.isfinite(x)).item())
        for c,meta in zip(study['components'],metas):
            w=mx.load(str(Path(c['root'])/'model.safetensors'))
            f.evaluation.validate_weights(expected,w,meta['initialTrainableKeys'],finite);weights.append(w)
        blended=interpolate(*weights,PROFILES[arm],finite,lambda a,b,t:((1-t)*a.astype(mx.float32)+t*b.astype(mx.float32)).astype(a.dtype))
        model.load_weights(list(blended.items()),strict=False);model.eval();mx.eval(model.parameters())
    except BaseException:
        if model is not None:del model
        mx.clear_cache();raise
    class Runtime:
        backend='mlx-untrained-parameter-interpolation'
        def __init__(self):self.tokenizer=tokenizer
        def score(self,packed):
            count=None
            try:
                with f.training.BackboneCounter(model.backbone.model) as count:
                    values=model(mx.array([packed['tokens']]),mx.array([packed['positions']]),mx.array([[True]*len(packed['positions'])]));mx.eval(values)
                return {'scores':values[0,:len(packed['positions'])].tolist(),'actualBackbonePythonForwards':count.count}
            except Exception as error:raise f.evaluation.ForwardFailure(str(error),count.count if count is not None else None) from error
        def close(self):
            nonlocal model
            model=None;mx.clear_cache()
    return Runtime()


def diagnostic(study,arm,budget,destination,loader=None):
    if arm not in PROFILES:raise ValueError('Predeclared blend required')
    f,metas=verify(study);dest=Path(destination);dest.mkdir(parents=True,exist_ok=False,mode=0o700)
    composition={'kind':'parameter-interpolation','trained':False,'alpha':PROFILES[arm],'components':study['components'],'arithmetic':'float32 sum, cast to original dtype; low-rank cross terms retained'}
    write(dest/'admission.json',{'study':study,'composition':composition,'resourceBudget':budget,'qualified':False})
    runtime=None;written=0
    try:
        load_started=time.perf_counter()
        runtime=(loader or load_runtime)(study,arm,budget,f,metas)
        load_ms=(time.perf_counter()-load_started)*1000
        rows=f.training.read_rows(Path(study['components'][0]['config']['dataRoot'])/'development.jsonl')[:60]
        with (dest/'raw.jsonl').open('x') as stream:
            def record(value):
                nonlocal written
                stream.write(f.protocol.canonical(value)+'\n');stream.flush();written+=1
            result=f.evaluation.evaluate_rows(rows,runtime.tokenizer,runtime.score,record)
        verify(study)
        result.update(version=VERSION,studyArm=arm,composition=composition,backend=runtime.backend,loadAndCompositionMs=load_ms,
                      independentSamples=0,qualified=False,resourceMode='shared',exclusiveResourceClaim=False,
                      sourceIntegrityAfter=True,rawSha256=sha(dest/'raw.jsonl'))
        write(dest/'summary.json',result);return result
    finally:
        try:
            if runtime is not None:runtime.close()
        finally:write(dest/'completion.json',{'rowsWritten':written,'summaryWritten':(dest/'summary.json').exists(),'qualified':False})


def main():
    parser=argparse.ArgumentParser();parser.add_argument('phase',choices=['prepare','run','worker'])
    for key in ['legacy-study','legacy-sha','f-study','f-sha','destination','study','budget','expected-sha']:parser.add_argument('--'+key)
    parser.add_argument('--arm',choices=list(PROFILES));args=parser.parse_args()
    if args.phase=='prepare':
        if not all([args.legacy_study,args.legacy_sha,args.f_study,args.f_sha,args.destination]):parser.error('All bound inputs and new destination required')
        prepare(args.legacy_study,args.legacy_sha,args.f_study,args.f_sha,args.destination);print(json.dumps({'prepared':True,'qualified':False}));return
    if not all([args.study,args.budget,args.arm,args.expected_sha]) or sha(args.study)!=args.expected_sha:parser.error('Immutable study/hash, shared budget and fixed arm required')
    study=read(args.study);budget=read(args.budget);guard.validate_budget(budget,time.time()*1000)
    f,_=verify(study);root=Path(args.study).resolve().parent;dest=root/args.arm
    if args.phase=='worker':result=diagnostic(study,args.arm,budget,dest)
    else:
        execution=root/(args.arm+'-execution.json');resource=root/(args.arm+'-resources.jsonl')
        if any(p.exists() or p.is_symlink() for p in [execution,resource,dest]):parser.error('Prior evidence must remain immutable')
        write(execution,{'status':'running','qualified':False,'studySha256':args.expected_sha,'resourceMode':'shared'})
        command=[sys.executable,str(Path(__file__).resolve()),'worker','--study',str(Path(args.study).resolve()),'--expected-sha',args.expected_sha,'--budget',str(Path(args.budget).resolve()),'--arm',args.arm]
        try:
            with resource.open('x') as stream:
                resource.chmod(0o600)
                def observe(event):stream.write(json.dumps(event)+'\n');stream.flush()
                result=guard.run_guarded(command,budget,study['sources'],f.verify_sources,f.stop_owned,f.inventory,observe=observe)
        except KeyboardInterrupt:result={'status':'stopped','reason':'operator-interrupted','qualified':False,'resourceMode':'shared'}
        except Exception as error:result={'status':'failed','reason':'admission-failure:'+type(error).__name__,'qualified':False,'resourceMode':'shared'}
        write(execution,result)
    print(json.dumps(result))
    if result.get('status') in ['stopped','failed']:raise SystemExit(1)


if __name__=='__main__':main()
