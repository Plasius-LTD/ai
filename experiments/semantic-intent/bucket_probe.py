"""Causal future-padding probes; complete inputs and observed outputs preserved."""
import argparse
from collections import Counter
import copy
import json
import math
from pathlib import Path
import sys
import time
import context_probe as probe
import shared_resource_guard as guard

HERE=Path(__file__).resolve().parent
VERSION='public-shape-buckets.v1'
PROFILES={'bucket32':32,'bucket64':64}
sha=probe.sha
read=probe.read
write=probe.write


def inputs(path,seal):
    if sha(path)!=seal:raise ValueError('Immutable Gstudy binding required')
    gs=read(path)
    if gs.get('version')!='public-language-trial.v1' or gs.get('qualified') is not False or not isinstance(gs.get('sources'),dict) or any(sha(p)!=h for p,h in gs['sources'].items()):
        raise RuntimeError('Complete Gsource closure drift before imports')
    probe.legacy_study(gs['legacyStudy'],gs['legacySha256'])
    return gs


def dependencies(gs):
    legacy=probe.legacy_study(gs['legacyStudy'],gs['legacySha256'])
    return probe.dependencies(legacy,HERE/'context_profiles.py')


def closure(gs):
    result=dict(gs['sources'])
    for name in ['bucket_probe.py','context_probe.py','context_profiles.py','shared_resource_guard.py','domain.py','dataset.py','protocol.py','training.py']:
        result[str(HERE/name)]=sha(HERE/name)
    return result


def construct(gpath,gseal,rows):
    gs=inputs(gpath,gseal);f,_=dependencies(gs);cfg=gs['config']
    root=Path(gpath).resolve().parent;cp=root/'train';baseline=root/'evaluate'
    ad=f.development_admission(cfg,gs['baseFiles'],cp,{'id':'metadata-only-not-resource-authority'})
    meta=f.evaluation.verify(cfg,ad,cp)
    f.evaluation.verify(cfg,read(baseline/'admission.json'),cp)
    records=f.training.read_rows(Path(cfg['dataRoot'])/'development.jsonl');raw=f.training.read_rows(baseline/'raw.jsonl')
    summary=read(baseline/'summary.json')
    expected={'version':f.evaluation.VERSION,'completeDevelopment':True,'rows':len(records),'expectedDevelopmentRows':len(records),
              'sourceIntegrityAfter':True,'qualified':False,'rawSha256':sha(baseline/'raw.jsonl'),
              'checkpointWeightsSha256':ad['checkpointWeightsSha256'],'checkpointMetadataSha256':ad['checkpointMetadataSha256'],
              'sourceDigest':ad['sourceDigest'],'configDigest':ad['configDigest'],'dataDigest':ad['dataDigest']}
    if any(summary.get(k)!=v for k,v in expected.items()) or len(raw)!=len(records) or rows not in [60,3000] or rows>len(records):
        raise ValueError('Complete bound control and declared fixed population required')
    if any(any(a.get(k)!=b[k] for k in ['id','packet','goldFields','goldIntent']) for a,b in zip(raw,records)):
        raise ValueError('Control packet or gold identity changed')
    if Counter(r['constructionFamily'] for r in records[:60])!={k:10 for k in f.training.dataset.DEV_FAMILIES}:
        raise ValueError('First60 must preserve ten per family')
    study={'version':VERSION,'gStudy':str(Path(gpath).resolve()),'gStudySha256':gseal,'config':cfg,
           'checkpoint':str(cp),'checkpointMetadataSha256':ad['checkpointMetadataSha256'],'checkpointWeightsSha256':meta['modelSha256'],
           'controlRawSha256':expected['rawSha256'],'controlSummarySha256':sha(baseline/'summary.json'),
           'profiles':PROFILES.copy(),'rows':rows,'sources':closure(gs),'resourceMode':'shared','qualified':False}
    return study,f,ad,meta,raw


def prepare(gpath,gseal,destination,rows=60):
    dest=Path(destination)
    if dest.exists() or dest.is_symlink():raise FileExistsError('New immutable bucket study required')
    s,*_=construct(gpath,gseal,rows)
    protected=[Path(gpath).resolve().parent,Path(s['config']['dataRoot']),Path(s['config']['base'])]
    if any(p==dest.resolve() or p in dest.resolve().parents for p in protected):raise ValueError('Cannot alter source/model/control inventories')
    dest.mkdir(parents=True,exist_ok=False,mode=0o700);write(dest/'study.json',s);return s


def verify(study):
    if study.get('version')!=VERSION or study.get('qualified') is not False or study.get('profiles')!=PROFILES or study.get('rows') not in [60,3000]:
        raise ValueError('Exact declared bucket study required')
    gs=inputs(study['gStudy'],study['gStudySha256'])
    if study.get('sources')!=closure(gs):raise RuntimeError('Complete outer source drift before imports')
    current,*deps=construct(study['gStudy'],study['gStudySha256'],study['rows'])
    if current!=study:raise RuntimeError('Control/source/data/model identity drift')
    return deps


def padded(packed,size,cap):
    tokens=packed['tokens'];positions=packed['positions']
    if type(size) is not int or size not in PROFILES.values() or type(cap) is not int or not 1<=cap<=4096 or not tokens or any(type(t) is not int or t<0 for t in tokens) or not positions or any(type(p) is not int or not 0<=p<len(tokens) for p in positions):
        raise ValueError('Complete valid encoding/query map and declared bucket required')
    length=size*((len(tokens)+size-1)//size)
    if length>cap:raise ValueError('Future padding would exceed cap; never truncate')
    result=copy.deepcopy(packed);result['tokens'].extend([0]*(length-len(tokens)));return result


def score_difference(a,b):
    if not isinstance(a,list) or not isinstance(b,list) or not a or len(a)!=len(b) or any(type(v) not in (int,float) or not math.isfinite(v) for v in a+b):return None
    return max(abs(x-y) for x,y in zip(a,b))


def diagnostic(study,arm,budget,destination,loader=None,*,verifier=None,packet_transform=None,profile_sizes=None,version=None):
    sizes=PROFILES if profile_sizes is None else profile_sizes
    if arm not in sizes:raise ValueError('Predeclared bucket required')
    guard.validate_budget(budget,time.time()*1000)
    verify_study=verify if verifier is None else verifier
    f,ad,meta,baseline=verify_study(study);ad['resourceAdmissionId']=budget['id']
    dest=Path(destination);dest.mkdir(parents=True,exist_ok=False,mode=0o700)
    write(dest/'admission.json',{'study':study,'resourceBudget':budget,'checkpointAdmission':ad,'qualified':False})
    runtime=None;written=0;same_fields=same_ir=0;differences=[];accounting={}
    try:
        started=time.perf_counter();runtime=(loader or f.load_runtime)(study['config'],ad,Path(study['checkpoint']),meta)
        load_ms=(time.perf_counter()-started)*1000
        rows=f.training.read_rows(Path(study['config']['dataRoot'])/'development.jsonl')[:study['rows']]
        originals=copy.deepcopy(rows) if packet_transform is not None else None
        if packet_transform is not None:
            rows=copy.deepcopy(rows)
            for row in rows:row['packet']=packet_transform(row['packet'],arm)
        def forward(packed):
            accounting.clear();new=padded(packed,sizes[arm],study['config']['maxTokens'])
            accounting.update(encodedTokens=len(packed['tokens']),paddingTokens=len(new['tokens'])-len(packed['tokens']),forwardedTokens=len(new['tokens']),forwardReturned=False)
            result=runtime.score(new,new['positions']);accounting['forwardReturned']=True;return result
        with (dest/'raw.jsonl').open('x') as stream:
            def record(value):
                nonlocal written,same_fields,same_ir
                if originals is not None:value['originalPacket']=originals[written]['packet']
                control=baseline[written];diff=score_difference(value['scores'],control['scores'])
                fields=value['selected'] is not None and value['selected']==control['selected']
                intent=value['rawIntent'] is not None and value['rawIntent']==control['rawIntent']
                same_fields+=fields;same_ir+=intent
                if diff is not None:differences.append(diff)
                counts={k:accounting.get(k) for k in ['encodedTokens','paddingTokens','forwardedTokens']}
                counts['processedTokens']=counts['forwardedTokens'] if accounting.get('forwardReturned') and value['actualBackbonePythonForwards']==1 else None
                value.update(studyArm=arm,computeAccounting=counts,sameFieldsAsControl=fields,sameIRAsControl=intent,maxAbsoluteScoreDifference=diff)
                stream.write(f.protocol.canonical(value)+'\n');stream.flush();written+=1;accounting.clear()
            result=f.evaluation.evaluate_rows(rows,runtime.tokenizer,forward,record)
        verify_study(study)
        result.update(version=VERSION if version is None else version,studyArm=arm,sameFieldsAsControl=same_fields,sameIRAsControl=same_ir,
                      comparableScoreRows=len(differences),exactScoreRows=sum(v==0 for v in differences),
                      maxAbsoluteScoreDifference=max(differences) if differences else None,loadMs=load_ms,backend=runtime.backend,
                      resourceMode='shared',exclusiveResourceClaim=False,independentSamples=0,sourceIntegrityAfter=True,
                      rawSha256=sha(dest/'raw.jsonl'),qualified=False)
        write(dest/'summary.json',result);return result
    finally:
        try:
            if runtime is not None:runtime.close()
        finally:write(dest/'completion.json',{'rowsWritten':written,'summaryWritten':(dest/'summary.json').exists(),'qualified':False})


def main():
    parser=argparse.ArgumentParser();parser.add_argument('phase',choices=['prepare','run','worker'])
    for key in ['g-study','g-sha','destination','study','budget','expected-sha']:parser.add_argument('--'+key)
    parser.add_argument('--rows',type=int,choices=[60,3000],default=60);parser.add_argument('--arm',choices=list(PROFILES));args=parser.parse_args()
    if args.phase=='prepare':
        if not all([args.g_study,args.g_sha,args.destination]):parser.error('Bound completed Gstudy and immutable destination required')
        prepare(args.g_study,args.g_sha,args.destination,args.rows);print(json.dumps({'prepared':True,'qualified':False}));return
    if not all([args.study,args.budget,args.arm,args.expected_sha]) or sha(args.study)!=args.expected_sha:parser.error('Immutable study/hash/shared budget/fixed profile required')
    study=read(args.study);budget=read(args.budget);guard.validate_budget(budget,time.time()*1000)
    f,*_=verify(study);root=Path(args.study).resolve().parent;dest=root/args.arm
    if args.phase=='worker':result=diagnostic(study,args.arm,budget,dest)
    else:
        execution=root/(args.arm+'-execution.json');resource=root/(args.arm+'-resources.jsonl')
        if any(p.exists() or p.is_symlink() for p in [dest,execution,resource]):parser.error('Preserve prior immutable execution')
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
    if result.get('status') in ['failed','stopped']:raise SystemExit(1)


if __name__=='__main__':main()
