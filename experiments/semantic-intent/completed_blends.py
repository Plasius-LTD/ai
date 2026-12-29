"""Untrained combinations of completed models, always the whole public population."""
import argparse
import json
import math
from pathlib import Path
import sys
import time
import context_probe as probe
import parameter_blends as blends
import shared_resource_guard as guard

VERSION='full-completed-parameter-blends.v1'
HERE=Path(__file__).resolve().parent
PROFILES={'retained75-rate25':.25,'retained50-rate50':.5,'retained25-rate75':.75}
ARMS=dict(zip(PROFILES,blends.PROFILES))
LIMIT=1200000
LOCAL=['completed_blends.py','parameter_blends.py','bucket_probe.py','context_probe.py','context_profiles.py','shared_resource_guard.py','domain.py','dataset.py','protocol.py','training.py']
sha=probe.sha
read=probe.read
write=probe.write


def inputs(paths,seals):
    if not isinstance(paths,(list,tuple)) or not isinstance(seals,(list,tuple)) or len(paths)!=3 or len(seals)!=3 or any(sha(p)!=h for p,h in zip(paths,seals)):raise ValueError('Three immutable parent/outer bindings required')
    parents=[read(p) for p in paths[:2]];outer=read(paths[2])
    for parent in parents:
        if (parent.get('version')!='public-language-trial.v1' or parent.get('qualified') is not False or parent.get('resourceMode')!='shared'
                or parent.get('trainingUpdates')!=6000 or not isinstance(parent.get('sources'),dict) or not parent['sources']
                or any(sha(p)!=h for p,h in parent['sources'].items())):raise RuntimeError('Complete completed-parent source identity required before imports')
    if (outer.get('version')!='durable-semantic-trial.v1' or outer.get('qualified') is not False or outer.get('resourceMode')!='shared'
            or not isinstance(outer.get('sources'),dict) or not outer['sources'] or any(sha(p)!=h for p,h in outer['sources'].items())):raise RuntimeError('Actual durable training source closure required')
    if parents[0]['legacySha256']!=parents[1]['legacySha256']:raise ValueError('Shared original maths required')
    legacy=probe.legacy_study(parents[0]['legacyStudy'],parents[0]['legacySha256'])
    if any(not set(legacy['sources']).issubset(p['sources']) for p in parents):raise ValueError('Original source closure missing')
    return parents,outer,legacy


def full_result(root,cfg,meta,f):
    root=Path(root)
    for phase in ['train','evaluate-padded']:
        receipt=read(root/(phase+'-execution.json'))
        if any(receipt.get(k)!=v for k,v in {'status':'finished','exitCode':0,'sourceIntegrityAfter':True,'cleanupSucceeded':True}.items()):raise ValueError('Completed source/owned-cleanup guards required')
    output=root/'evaluate-padded';summary=read(output/'summary.json')
    expected={'rows':3000,'expectedDevelopmentRows':3000,'completeDevelopment':True,'sourceIntegrityAfter':True,'qualified':False,
              'rawSha256':sha(output/'raw.jsonl'),'checkpointWeightsSha256':meta['modelSha256'],'noWarmup':True,'noRetries':True,'noScoreCache':True,'paddingBucket':32}
    if any(summary.get(k)!=v for k,v in expected.items()):raise ValueError('Bound full padded evaluation required')
    source=f.training.read_rows(Path(cfg['dataRoot'])/'development.jsonl');raw=f.training.read_rows(output/'raw.jsonl')
    if len(source)!=3000 or len(raw)!=3000 or len({r['id'] for r in raw})!=3000:raise ValueError('Every original case required')
    for a,b in zip(raw,source):
        if any(a.get(k)!=b[k] for k in ['id','packet','goldFields','goldIntent']):raise ValueError('Original request/gold identity changed')
        if (type(a['exactIR']) is not bool or a['exactIR']!=(a['rawIntent']==a['goldIntent']) or type(a['actualBackbonePythonForwards']) is not int or a['actualBackbonePythonForwards']!=1 or a['error'] is not None
                or type(a['elapsedMs']) not in (int,float) or not math.isfinite(a['elapsedMs']) or a['elapsedMs']<0 or type(a['timedOut']) is not bool or a['timedOut']!=(a['elapsedMs']>=250) or type(a['onTime']) is not bool or a['onTime']==a['timedOut'] or a['confidence'] is not None or a['binding'] is not None or a['qualified'] is not False):raise ValueError('Raw outcomes/forwards/deadline/confidence identity changed')
    counts={'exactIR':sum(r['exactIR'] for r in raw),'lateRows':sum(r['timedOut'] for r in raw),'errorRows':sum(r['error'] is not None for r in raw)}
    if any(summary.get(k)!=v for k,v in counts.items()):raise ValueError('Counters differ from complete raw population')
    return {'rows':3000,**counts,'rawSha256':sha(output/'raw.jsonl'),'summarySha256':sha(output/'summary.json'),
            'trainingReceiptSha256':sha(root/'train-execution.json'),'evaluationReceiptSha256':sha(root/'evaluate-padded-execution.json')},{r['id'] for r in raw if r['exactIR']}


def construct(paths,seals):
    parents,outer,legacy=inputs(paths,seals)
    sources={**parents[0]['sources'],**parents[1]['sources'],**outer['sources'],**{str(HERE/n):sha(HERE/n) for n in LOCAL}}
    f,_=probe.dependencies(legacy,HERE/'context_profiles.py')
    configs=[p['config'] for p in parents]
    for cfg,rate in zip(configs,[.0001,.0002]):
        if cfg['updates']!=6000 or cfg['optimizer']['learningRate']!=rate:raise ValueError('Fixed6000 retained/rate parents required')
    def comparable(cfg):return {k:v for k,v in cfg.items() if k not in ['dataRoot','dataManifestDigest','optimizer']}
    if (comparable(configs[0])!=comparable(configs[1]) or {k:v for k,v in configs[0]['optimizer'].items() if k!='learningRate'}!={k:v for k,v in configs[1]['optimizer'].items() if k!='learningRate'}
            or parents[0]['baseFiles']!=parents[1]['baseFiles']):raise ValueError('Only declared rate and corpus provenance may differ')
    components=[];metas=[];good=[];plans=[]
    for label,parent,path,cfg in zip(['retained','rate'],parents,paths[:2],configs):
        root=Path(path).resolve().parent;train=root/'train'
        ad=f.development_admission(cfg,parent['baseFiles'],train,{'id':'CPU-metadata-only-not-resource-authority'})
        meta=f.evaluation.verify(cfg,ad,train);result,correct=full_result(root,cfg,meta,f)
        if label=='rate':
            digest=f.protocol.digest(outer);receipt=read(root/'train-execution.json')
            if meta.get('outerSourceDigest')!=digest or receipt.get('outerStudySha256')!=digest or meta.get('runner')!='durable-experiment.v1':raise ValueError('Actual durable model provenance differs')
        elif meta.get('outerSourceDigest') is not None:raise ValueError('Declared retained original control required')
        components.append({'label':label,'root':str(train),'config':cfg,'metadataSha256':ad['checkpointMetadataSha256'],'weightsSha256':ad['checkpointWeightsSha256'],'evaluation':result})
        metas.append(meta);good.append(correct);plans.append(read(train/'batch-plan.json'))
    if metas[0]['initialTrainableKeys']!=metas[1]['initialTrainableKeys'] or len(plans[0])!=6000 or plans[0]!=plans[1]:raise ValueError('Complete parameter keys and semantic batch plans must match')
    complement={'retainedOnlyCorrect':len(good[0]-good[1]),'rateOnlyCorrect':len(good[1]-good[0])}
    if not all(complement.values()):raise ValueError('No complementary correct cases for combination')
    s={'version':VERSION,'parentStudies':[str(Path(p).resolve()) for p in paths],'parentSha256':list(seals),'sources':sources,'components':components,
       'profiles':PROFILES.copy(),'rows':3000,'complementarity':complement,'resourceMode':'shared','qualified':False,'trainedComposition':False}
    return s,f,metas


def prepare(paths,seals,destination):
    dest=Path(destination)
    if dest.exists() or dest.is_symlink():raise FileExistsError('New immutable full-population study required')
    s,_,_=construct(paths,seals)
    protected=[Path(p).resolve().parent for p in paths]+[Path(p).resolve().parent for p in s['sources']]+[Path(c['config'][k]).resolve() for c in s['components'] for k in ['dataRoot','base']]
    if any(p==dest.resolve() or p in dest.resolve().parents for p in protected):raise ValueError('Output cannot alter parents/source/data/base')
    dest.mkdir(parents=True,exist_ok=False,mode=0o700);write(dest/'study.json',s);return s


def verify(study):
    if (not isinstance(study,dict) or study.get('version')!=VERSION or study.get('rows')!=3000 or study.get('profiles')!=PROFILES
            or study.get('qualified') is not False or study.get('trainedComposition') is not False or study.get('resourceMode')!='shared'):raise ValueError('Fixed untrained full-population profiles required')
    sealed=study.get('sources')
    if not isinstance(sealed,dict) or not sealed or any(sha(p)!=h for p,h in sealed.items()):raise RuntimeError('Full outer source drift before dependency imports')
    current,f,metas=construct(study['parentStudies'],study['parentSha256'])
    if current!=study:raise RuntimeError('Completed parent/config/data/outcome identity drift')
    return f,metas


def diagnostic(study,arm,budget,destination,loader=None):
    if arm not in PROFILES:raise ValueError('Predeclared full-population profile required')
    f,metas=verify(study);import bucket_probe
    dest=Path(destination);dest.mkdir(parents=True,exist_ok=False,mode=0o700)
    composition={'kind':'untrained-parameter-interpolation','trained':False,'alpha':PROFILES[arm],'parents':study['components'],
                 'arithmetic':'float32 weighted sum then original dtype; LoRA factor cross terms retained'}
    write(dest/'admission.json',{'study':study,'composition':composition,'budget':budget,'qualified':False})
    runtime=None;written=0;accounting={}
    try:
        started=time.perf_counter();runtime=(loader or blends.load_runtime)(study,ARMS[arm],budget,f,metas);load_ms=(time.perf_counter()-started)*1000
        rows=f.training.read_rows(Path(study['components'][0]['config']['dataRoot'])/'development.jsonl')
        if len(rows)!=3000:raise ValueError('All3000original requests required')
        def forward(packed):
            accounting.clear();new=bucket_probe.padded(packed,32,4096)
            accounting.update(encodedTokens=len(packed['tokens']),paddingTokens=len(new['tokens'])-len(packed['tokens']),processedTokens=None)
            value=runtime.score(new)
            if value['actualBackbonePythonForwards']==1:accounting['processedTokens']=len(new['tokens'])
            return value
        with (dest/'raw.jsonl').open('x') as stream:
            def record(value):
                nonlocal written
                value['computeAccounting']=dict(accounting);stream.write(f.protocol.canonical(value)+'\n');stream.flush();written+=1;accounting.clear()
            result=f.evaluation.evaluate_rows(rows,runtime.tokenizer,forward,record)
        verify(study)
        result.update(version=VERSION,studyArm=arm,composition=composition,rowsWritten=written,completeDevelopment=written==3000,expectedDevelopmentRows=3000,
                      independentSamples=0,qualified=False,backend=runtime.backend,loadAndCompositionMs=load_ms,paddingBucket=32,resourceMode='shared',
                      exclusiveResourceClaim=False,sourceIntegrityAfter=True,rawSha256=sha(dest/'raw.jsonl'))
        write(dest/'summary.json',result);return result
    finally:
        try:
            if runtime is not None:runtime.close()
        finally:write(dest/'completion.json',{'rowsWritten':written,'summaryWritten':(dest/'summary.json').exists(),'qualified':False})


def execute(path,seal,arm,budget):
    if arm not in PROFILES or sha(path)!=seal:raise ValueError('Immutable study/hash and fixed profile required')
    guard.validate_budget(budget,time.time()*1000,LIMIT);study=read(path);f,_=verify(study);root=Path(path).resolve().parent
    dest=root/arm;receipt=root/(arm+'-execution.json');resource=root/(arm+'-resources.jsonl');bp=root/(arm+'-worker-budget.json')
    if any(p.exists() or p.is_symlink() for p in [dest,receipt,resource,bp]):raise FileExistsError('Preserve previous full-population executions')
    with bp.open('x') as stream:bp.chmod(0o600);stream.write(json.dumps(budget,indent=2)+'\n')
    command=[sys.executable,str(HERE/'completed_blends.py'),'worker','--study',str(Path(path).resolve()),'--expected-sha',seal,'--arm',arm,'--budget',str(bp)]
    write(receipt,{'status':'running','studySha256':seal,'qualified':False})
    try:
        with resource.open('x') as stream:
            resource.chmod(0o600)
            def observe(value):stream.write(json.dumps(value)+'\n');stream.flush()
            result=guard.run_guarded(command,budget,study['sources'],f.verify_sources,f.stop_owned,f.inventory,observe=observe,budget_limit_ms=LIMIT)
        verify(study)
    except KeyboardInterrupt:result={'status':'stopped','reason':'operator-interrupted','qualified':False}
    except Exception as error:result={'status':'failed','reason':'full-population-integrity:'+type(error).__name__,'qualified':False}
    result.update(studySha256=seal,arm=arm);write(receipt,result);return result


def main():
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['prepare','run','worker'])
    for key in ['left-study','left-sha','right-study','right-sha','right-outer','outer-sha','destination','study','expected-sha','budget']:p.add_argument('--'+key)
    p.add_argument('--arm',choices=list(PROFILES));a=p.parse_args()
    if a.phase=='prepare':
        if not all([a.left_study,a.left_sha,a.right_study,a.right_sha,a.right_outer,a.outer_sha,a.destination]):p.error('All immutable completed-parent/outer inputs required')
        result=prepare([a.left_study,a.right_study,a.right_outer],[a.left_sha,a.right_sha,a.outer_sha],a.destination)
    else:
        if not all([a.study,a.expected_sha,a.budget,a.arm]) or sha(a.study)!=a.expected_sha:p.error('Immutable full study/profile and shared budget required')
        budget=read(a.budget);guard.validate_budget(budget,time.time()*1000,LIMIT)
        if a.phase=='worker':result=diagnostic(read(a.study),a.arm,budget,Path(a.study).resolve().parent/a.arm)
        else:result=execute(a.study,a.expected_sha,a.arm,budget)
    print(json.dumps(result))
    if result.get('status') in ['stopped','failed']:raise SystemExit(1)

if __name__=='__main__':main()
