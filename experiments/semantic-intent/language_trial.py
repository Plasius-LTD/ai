"""Sealed data-only training factor, reusing the frozen trainer/evaluator."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
import time
import context_probe as probe
import shared_resource_guard as guard

VERSION='public-language-trial.v1'
HERE=Path(__file__).resolve().parent
LIMITS={'train':4500000,'evaluate':1200000}
DATA_KEYS={'dataRoot','dataFiles','dataManifestDigest'}
sha=probe.sha
read=probe.read
write=probe.write


def closure(legacy):
    paths=set(legacy['sources'])|{str(HERE/name) for name in [
        'language_trial.py','language_coverage.py','retained_coverage.py','context_probe.py','context_profiles.py',
        'shared_resource_guard.py','domain.py','dataset.py','protocol.py','training.py']}
    return {p:sha(p) for p in sorted(paths)}


def construct(legacy_path, legacy_sha, control, corpus):
    legacy=probe.legacy_study(legacy_path,legacy_sha)
    for name in ['language_coverage','retained_coverage','context_profiles']:
        cached=sys.modules.get(name)
        if cached is not None and Path(getattr(cached,'__file__','')).resolve()!=HERE/(name+'.py'):
            raise RuntimeError('Conflicting cached authorship module; fresh process required')
    f,_=probe.dependencies(legacy,HERE/'context_profiles.py')
    spec=importlib.util.spec_from_file_location('sealed_language_coverage',HERE/'language_coverage.py')
    coverage=importlib.util.module_from_spec(spec);spec.loader.exec_module(coverage)
    original=f.extended_training_config(legacy['originalConfig'])
    original_base=legacy['originalAdmission']['baseFiles']
    ad=f.development_admission(original,original_base,control,{'id':'metadata-only-not-resource-authority'})
    f.evaluation.verify(original,ad,control)
    manifest=coverage.verify_prepared(corpus,original['dataRoot'],original['dataManifestDigest'])
    config={**original,'dataRoot':str(Path(corpus).resolve()),'dataFiles':manifest['files'],
            'dataManifestDigest':sha(Path(corpus)/'manifest.json')}
    s={'version':VERSION,'legacyStudy':str(Path(legacy_path).resolve()),'legacySha256':legacy_sha,
       'control':str(Path(control).resolve()),'controlWeightsSha256':ad['checkpointWeightsSha256'],
       'controlMetadataSha256':ad['checkpointMetadataSha256'],'baseFiles':original_base,
       'corpus':str(Path(corpus).resolve()),'corpusManifestSha256':config['dataManifestDigest'],
       'config':config,'sources':closure(legacy),'resourceMode':'shared','qualified':False}
    f.training.verify_admission(config,training_admission(s,f,'metadata-only-not-resource-authority'))
    return s,f,coverage


def training_admission(study,f,resource_id):
    cfg=study['config']
    return {'purpose':'public-semantic-factor-pilot','resourceAdmissionId':resource_id,
            'sourceDigest':f.protocol.digest(cfg['sourceFiles']),'configDigest':f.protocol.digest(cfg),
            'dataDigest':f.protocol.digest(cfg['dataFiles']),'baseFiles':study['baseFiles']}


def prepare(legacy_path,legacy_sha,control,corpus,destination):
    dest=Path(destination)
    if dest.exists() or dest.is_symlink():raise FileExistsError('New immutable trial required')
    s,_,_=construct(legacy_path,legacy_sha,control,corpus)
    legacy=read(legacy_path)
    protected=[Path(p).resolve() for p in [corpus,control,legacy['originalConfig']['dataRoot'],s['config']['base']]]
    if any(p==dest.resolve() or p in dest.resolve().parents for p in protected):
        raise ValueError('Trial cannot alter source/data/model inventories')
    dest.mkdir(parents=True,exist_ok=False,mode=0o700);write(dest/'study.json',s)
    return s


def verify(study):
    if not isinstance(study,dict) or study.get('version')!=VERSION or study.get('qualified') is not False or study.get('resourceMode')!='shared':
        raise ValueError('Declared unqualified shared trial required')
    legacy=probe.legacy_study(study['legacyStudy'],study['legacySha256'])
    if study.get('sources')!=closure(legacy):
        raise RuntimeError('Complete source drift before dependency imports')
    current,f,coverage=construct(study['legacyStudy'],study['legacySha256'],study['control'],study['corpus'])
    if current!=study:raise RuntimeError('Data/config/base/control/source identity drift')
    return f,coverage


def execute(study_path,expected_sha,phase,budget):
    if phase not in LIMITS or sha(study_path)!=expected_sha:
        raise ValueError('Declared phase and immutable study binding required')
    guard.validate_budget(budget,time.time()*1000,LIMITS[phase])
    study=read(study_path);f,_=verify(study)
    root=Path(study_path).resolve().parent;dest=root/phase
    execution=root/(phase+'-execution.json')
    files=[dest,execution,root/(phase+'-config.json'),root/(phase+'-admission.json'),root/(phase+'-resources.jsonl')]
    if any(p.exists() or p.is_symlink() for p in files):raise FileExistsError('Preserve every prior execution')
    checkpoint=root/'train'
    if phase=='train':
        admission=training_admission(study,f,budget['id'])
        f.training.verify_admission(study['config'],admission)
        script=Path(f.training.__file__)
    else:
        admission=f.development_admission(study['config'],study['baseFiles'],checkpoint,budget)
        f.evaluation.verify(study['config'],admission,checkpoint)
        script=Path(f.evaluation.__file__)
    write(files[2],study['config']);write(files[3],admission)
    command=[sys.executable,str(script),'--config',str(files[2]),'--admission',str(files[3]),'--destination',str(dest)]
    if phase=='evaluate':command+=['--checkpoint',str(checkpoint)]
    write(execution,{'status':'running','studySha256':expected_sha,'budget':budget,'phase':phase,'resourceMode':'shared','qualified':False})
    try:
        with files[4].open('x') as stream:
            files[4].chmod(0o600)
            def observe(event):stream.write(json.dumps(event)+'\n');stream.flush()
            result=guard.run_guarded(command,budget,study['sources'],f.verify_sources,f.stop_owned,f.inventory,
                                     observe=observe,budget_limit_ms=LIMITS[phase])
        verify(study)
    except KeyboardInterrupt:
        result={'status':'stopped','reason':'operator-interrupted','resourceMode':'shared','qualified':False}
    except Exception as error:
        result={'status':'failed','reason':'phase-integrity-failure:'+type(error).__name__,'resourceMode':'shared','qualified':False}
    result.update(studySha256=expected_sha,budget=budget,phase=phase)
    write(execution,result)
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('phase',choices=['prepare',*LIMITS])
    for key in ['legacy-study','legacy-sha','control','corpus','destination','study','expected-sha','budget']:
        parser.add_argument('--'+key)
    args=parser.parse_args()
    if args.phase=='prepare':
        if not all([args.legacy_study,args.legacy_sha,args.control,args.corpus,args.destination]):parser.error('All immutable input/output bindings required')
        prepare(args.legacy_study,args.legacy_sha,args.control,args.corpus,args.destination)
        print(json.dumps({'prepared':True,'qualified':False}));return
    if not all([args.study,args.expected_sha,args.budget]):parser.error('Sealed study/hash and shared operator budget required')
    result=execute(args.study,args.expected_sha,args.phase,read(args.budget))
    print(json.dumps(result))
    if result['status']!='finished':raise SystemExit(1)


if __name__=='__main__':main()
