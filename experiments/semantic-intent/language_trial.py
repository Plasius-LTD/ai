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
LIMITS={'train':4500000,'evaluate':1200000,'evaluate-padded':1200000}
DATA_KEYS={'dataRoot','dataFiles','dataManifestDigest'}
sha=probe.sha
read=probe.read
write=probe.write


def closure(legacy):
    paths=set(legacy['sources'])|{str(HERE/name) for name in [
        'language_trial.py','language_coverage.py','retained_coverage.py','binding_curriculum.py','additive_binding.py','ontology_contrast.py','flow_language.py','context_probe.py','context_profiles.py',
        'paired_flow_trial.py','shared_resource_guard.py','domain.py','dataset.py','protocol.py','training.py','bucket_probe.py']}
    return {p:sha(p) for p in sorted(paths)}


def construct(legacy_path, legacy_sha, control, corpus,updates=3000,learning_rate=None):
    if type(updates) is not int or updates not in [3000,4500,6000]:raise ValueError('Declared fixed training schedule required')
    if learning_rate is not None and (type(learning_rate) is not float or learning_rate not in [.0001,.0002]):raise ValueError('Declared finite learning rate required')
    legacy=probe.legacy_study(legacy_path,legacy_sha)
    for name in ['language_coverage','retained_coverage','binding_curriculum','additive_binding','ontology_contrast','flow_language','context_profiles']:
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
    config={**original,'updates':updates,'dataRoot':str(Path(corpus).resolve()),'dataFiles':manifest['files'],
            'dataManifestDigest':sha(Path(corpus)/'manifest.json')}
    if learning_rate is not None:config['optimizer']={**config['optimizer'],'learningRate':learning_rate}
    s={'version':VERSION,'legacyStudy':str(Path(legacy_path).resolve()),'legacySha256':legacy_sha,
       'control':str(Path(control).resolve()),'controlWeightsSha256':ad['checkpointWeightsSha256'],
       'controlMetadataSha256':ad['checkpointMetadataSha256'],'baseFiles':original_base,
       'corpus':str(Path(corpus).resolve()),'corpusManifestSha256':config['dataManifestDigest'],
       'config':config,'trainingUpdates':updates,'sources':closure(legacy),'resourceMode':'shared','qualified':False}
    if learning_rate is not None:s['learningRate']=learning_rate
    f.training.verify_admission(config,training_admission(s,f,'metadata-only-not-resource-authority'))
    return s,f,coverage


def training_admission(study,f,resource_id):
    cfg=study['config']
    return {'purpose':'public-semantic-factor-pilot','resourceAdmissionId':resource_id,
            'sourceDigest':f.protocol.digest(cfg['sourceFiles']),'configDigest':f.protocol.digest(cfg),
            'dataDigest':f.protocol.digest(cfg['dataFiles']),'baseFiles':study['baseFiles']}


def prepare(legacy_path,legacy_sha,control,corpus,destination,updates=3000,learning_rate=None):
    dest=Path(destination)
    if dest.exists() or dest.is_symlink():raise FileExistsError('New immutable trial required')
    s,_,_=construct(legacy_path,legacy_sha,control,corpus,updates,learning_rate)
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
    current,f,coverage=construct(study['legacyStudy'],study['legacySha256'],study['control'],study['corpus'],study['trainingUpdates'],study.get('learningRate'))
    if current!=study:raise RuntimeError('Data/config/base/control/source identity drift')
    return f,coverage


def checkpoint_admission(study,f,checkpoint,budget):
    ad=f.development_admission(study['config'],study['baseFiles'],checkpoint,budget)
    return ad,f.evaluation.verify(study['config'],ad,checkpoint)


def evaluate_padded(study,budget,destination,loader=None):
    guard.validate_budget(budget,time.time()*1000,LIMITS['evaluate-padded'])
    f,_=verify(study)
    import bucket_probe
    dest=Path(destination);checkpoint=dest.parent/'train'
    ad,meta=checkpoint_admission(study,f,checkpoint,budget)
    dest.mkdir(parents=True,exist_ok=False,mode=0o700)
    write(dest/'admission.json',ad);write(dest/'training-config.json',study['config'])
    runtime=None;written=0;accounting={}
    try:
        started=time.perf_counter();runtime=(loader or f.load_runtime)(study['config'],ad,checkpoint,meta)
        load_ms=(time.perf_counter()-started)*1000
        rows=f.training.read_rows(Path(study['corpus'])/'development.jsonl')
        def forward(packed):
            accounting.clear();new=bucket_probe.padded(packed,32,study['config']['maxTokens'])
            accounting.update(encodedTokens=len(packed['tokens']),paddingTokens=len(new['tokens'])-len(packed['tokens']),processedTokens=None)
            outcome=runtime.score(new,new['positions'])
            if outcome['actualBackbonePythonForwards']==1:accounting['processedTokens']=len(new['tokens'])
            return outcome
        with (dest/'raw.jsonl').open('x') as stream:
            def record(value):
                nonlocal written
                value['computeAccounting']=dict(accounting);stream.write(f.protocol.canonical(value)+'\n');stream.flush();written+=1;accounting.clear()
            result=f.evaluation.evaluate_rows(rows,runtime.tokenizer,forward,record)
        verify(study);checkpoint_admission(study,f,checkpoint,budget)
        result.update(completeDevelopment=written==len(rows),expectedDevelopmentRows=len(rows),sourceIntegrityAfter=True,
                      checkpointWeightsSha256=ad.get('checkpointWeightsSha256'),loadMs=load_ms,backend=runtime.backend,
                      paddingBucket=32,resourceMode='shared',exclusiveResourceClaim=False,qualified=False,rawSha256=sha(dest/'raw.jsonl'))
        write(dest/'summary.json',result);return result
    finally:
        try:
            if runtime is not None:runtime.close()
        finally:write(dest/'completion.json',{'rowsWritten':written,'summaryWritten':(dest/'summary.json').exists(),'qualified':False})


def execute(study_path,expected_sha,phase,budget,paired=None):
    if phase not in LIMITS or sha(study_path)!=expected_sha:
        raise ValueError('Declared phase and immutable study binding required')
    guard.validate_budget(budget,time.time()*1000,LIMITS[phase])
    study=read(study_path);f,_=verify(study)
    variant=read(Path(study['corpus'])/'manifest.json')['variant']
    if variant=='flow-language-contrast' and paired is None:
        raise ValueError('Declared pre-execution matched pair receipt required')
    if paired is not None:
        import paired_flow_trial
        if set(paired)!={'receipt','receiptSha','control','controlSha','candidate','candidateSha'}:
            raise ValueError('Complete sealed pair bindings required')
        member='candidate' if variant=='flow-language-contrast' else 'control'
        if Path(paired[member]).resolve()!=Path(study_path).resolve() or paired[member+'Sha']!=expected_sha:
            raise ValueError('Execution must bind a member of the declared pair')
        paired_flow_trial.verify_receipt(paired['receipt'],paired['receiptSha'],paired['control'],paired['controlSha'],
                                         paired['candidate'],paired['candidateSha'])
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
    if phase=='evaluate-padded':
        command=[sys.executable,str(Path(__file__).resolve()),'padded-worker','--study',str(Path(study_path).resolve()),'--expected-sha',expected_sha,'--budget-json',json.dumps(budget)]
    pair_metadata={} if paired is None else {'pairReceiptSha256':paired['receiptSha']}
    write(execution,{'status':'running','studySha256':expected_sha,'budget':budget,'phase':phase,'resourceMode':'shared','qualified':False,**pair_metadata})
    try:
        with files[4].open('x') as stream:
            files[4].chmod(0o600)
            def observe(event):stream.write(json.dumps(event)+'\n');stream.flush()
            result=guard.run_guarded(command,budget,study['sources'],f.verify_sources,f.stop_owned,f.inventory,
                                     observe=observe,budget_limit_ms=LIMITS[phase])
        verify(study)
        if paired is not None:
            paired_flow_trial.verify_receipt(paired['receipt'],paired['receiptSha'],paired['control'],paired['controlSha'],
                                             paired['candidate'],paired['candidateSha'])
    except KeyboardInterrupt:
        result={'status':'stopped','reason':'operator-interrupted','resourceMode':'shared','qualified':False}
    except Exception as error:
        result={'status':'failed','reason':'phase-integrity-failure:'+type(error).__name__,'resourceMode':'shared','qualified':False}
    result.update(studySha256=expected_sha,budget=budget,phase=phase,**pair_metadata)
    write(execution,result)
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('phase',choices=['prepare',*LIMITS,'padded-worker'])
    parser.add_argument('--updates',type=int,choices=[3000,4500,6000],default=3000)
    parser.add_argument('--budget-json')
    parser.add_argument('--learning-rate',type=float,choices=[.0001,.0002])
    for key in ['legacy-study','legacy-sha','control','corpus','destination','study','expected-sha','budget','paired-bindings']:
        parser.add_argument('--'+key)
    args=parser.parse_args()
    if args.phase!='prepare' and args.learning_rate is not None:parser.error('Learning rate must be predeclared in immutable study')
    if args.phase=='prepare':
        if not all([args.legacy_study,args.legacy_sha,args.control,args.corpus,args.destination]):parser.error('All immutable input/output bindings required')
        prepare(args.legacy_study,args.legacy_sha,args.control,args.corpus,args.destination,args.updates,args.learning_rate)
        print(json.dumps({'prepared':True,'qualified':False}));return
    if args.phase=='padded-worker':
        if not all([args.study,args.expected_sha,args.budget_json]) or sha(args.study)!=args.expected_sha:parser.error('Sealed worker binding required')
        result=evaluate_padded(read(args.study),json.loads(args.budget_json),Path(args.study).resolve().parent/'evaluate-padded')
        print(json.dumps(result));return
    if not all([args.study,args.expected_sha,args.budget]):parser.error('Sealed study/hash and shared operator budget required')
    result=execute(args.study,args.expected_sha,args.phase,read(args.budget),**({'paired':read(args.paired_bindings)} if args.paired_bindings else {}))
    print(json.dumps(result))
    if result['status']!='finished':raise SystemExit(1)


if __name__=='__main__':main()
