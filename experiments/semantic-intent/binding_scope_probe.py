"""Sealed full-population generic scope instructions; no inference answer repair."""
import argparse
import copy
import json
from pathlib import Path
import sys
import time
import bucket_probe as bucket
import context_probe as probe
import shared_resource_guard as guard

HERE=Path(__file__).resolve().parent
VERSION='public-binding-scope.v1'
PROFILES={'identity':32,'target':32,'combined':32}
IDENTITY=(
    'Interpret the intent stated in originalRequest. Named resources are identities: '
    'preserve the requested resource name even when another resource has related properties. '
    'Keep desired resources and prohibited resources separate. Knowledge explains names; '
    'it does not replace a stated value.\n'
)
TARGET=(
    'Describe the requested target policy, not the entity currently satisfying it. '
    'Preserve stated conditions and their polarity without evaluating whether they hold now. '
    'Current facts and selected references ground later execution, not replacement of an '
    'explicitly stated policy. Preserve stated numeric parameters.\n'
)
CONTRACTS={'identity':IDENTITY,'target':TARGET,'combined':IDENTITY+TARGET}
sha=probe.sha
read=probe.read
write=probe.write


def transform(packet,arm):
    if arm not in CONTRACTS:raise ValueError('Fixed generic contract required')
    import protocol
    protocol.validate(packet)
    result=copy.deepcopy(packet);result['context']=CONTRACTS[arm]+packet['context']
    result['requestId']=protocol.digest({'contract':CONTRACTS[arm],'original':packet})
    protocol.validate(result);return result


def closure(gs):
    result=bucket.closure(gs);result[str(Path(__file__).resolve())]=sha(__file__);return result


def construct(gpath,gseal):
    gs=bucket.inputs(gpath,gseal);f,_=bucket.dependencies(gs);cfg=gs['config']
    root=Path(gpath).resolve().parent;cp=root/'train';baseline=root/'evaluate-padded'
    ad=f.development_admission(cfg,gs['baseFiles'],cp,{'id':'metadata-only-not-resource-authority'})
    meta=f.evaluation.verify(cfg,ad,cp)
    records=f.training.read_rows(Path(cfg['dataRoot'])/'development.jsonl');raw=f.training.read_rows(baseline/'raw.jsonl')
    summary=read(baseline/'summary.json')
    expected={'completeDevelopment':True,'rows':len(records),'expectedDevelopmentRows':len(records),
              'sourceIntegrityAfter':True,'qualified':False,'rawSha256':sha(baseline/'raw.jsonl'),
              'checkpointWeightsSha256':ad['checkpointWeightsSha256']}
    if any(summary.get(k)!=v for k,v in expected.items()) or len(raw)!=len(records) or len(records) not in [60,3000]:
        raise ValueError('Complete bound padded control population required')
    if any(any(a.get(k)!=b[k] for k in ['id','packet','goldFields','goldIntent']) for a,b in zip(raw,records)):
        raise ValueError('Control packet/gold identity changed')
    study={'version':VERSION,'gStudy':str(Path(gpath).resolve()),'gStudySha256':gseal,'config':cfg,
           'checkpoint':str(cp),'checkpointMetadataSha256':ad['checkpointMetadataSha256'],'checkpointWeightsSha256':meta['modelSha256'],
           'controlRawSha256':expected['rawSha256'],'controlSummarySha256':sha(baseline/'summary.json'),
           'profiles':PROFILES.copy(),'contracts':CONTRACTS.copy(),'rows':len(records),'sources':closure(gs),
           'resourceMode':'shared','qualified':False}
    return study,f,ad,meta,raw


def prepare(gpath,gseal,destination):
    dest=Path(destination)
    if dest.exists() or dest.is_symlink():raise FileExistsError('New immutable scope study required')
    s,*_=construct(gpath,gseal)
    protected=[Path(gpath).resolve().parent,Path(s['config']['dataRoot']),Path(s['config']['base'])]
    if any(p==dest.resolve() or p in dest.resolve().parents for p in protected):raise ValueError('Cannot alter source/model/control inventories')
    dest.mkdir(parents=True,exist_ok=False,mode=0o700);write(dest/'study.json',s);return s


def verify(study):
    if study.get('version')!=VERSION or study.get('qualified') is not False or study.get('profiles')!=PROFILES or study.get('contracts')!=CONTRACTS:
        raise ValueError('Exact fixed scope study required')
    gs=bucket.inputs(study['gStudy'],study['gStudySha256'])
    if study.get('sources')!=closure(gs):raise RuntimeError('Complete outer source drift before imports')
    current,*deps=construct(study['gStudy'],study['gStudySha256'])
    if current!=study:raise RuntimeError('Control/source/data/model identity drift')
    return deps


def diagnostic(study,arm,budget,destination,loader=None):
    return bucket.diagnostic(study,arm,budget,destination,loader,verifier=verify,
                             packet_transform=transform,profile_sizes=PROFILES,version=VERSION)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('phase',choices=['prepare','run','worker'])
    for key in ['g-study','g-sha','destination','study','budget','expected-sha']:parser.add_argument('--'+key)
    parser.add_argument('--arm',choices=list(PROFILES));args=parser.parse_args()
    if args.phase=='prepare':
        if not all([args.g_study,args.g_sha,args.destination]):parser.error('Bound completed study and immutable destination required')
        prepare(args.g_study,args.g_sha,args.destination);print(json.dumps({'prepared':True,'qualified':False}));return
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
