"""Admit fresh public data plans, never invent completed training evidence."""
import argparse
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
cached_role=sys.modules.get('role_training')
if cached_role is not None and Path(getattr(cached_role,'__file__','')).resolve()!=HERE/'role_training.py':
    raise RuntimeError('Conflicting cached role verifier; fresh process required')
import role_training as role

VERSION='fresh-data-role-training.v1'
PROFILE='literal-mentions.v1'


def _plan(path,seal):
    if role.state.sha(path)!=seal:raise ValueError('Immutable fresh data plan required')
    plan=role.probe.read(path)
    if (not isinstance(plan,dict) or plan.get('version')!='public-language-trial.v1'
            or plan.get('qualified') is not False or plan.get('resourceMode')!='shared'
            or type(plan.get('trainingUpdates')) is not int or plan['trainingUpdates']!=3000):
        raise ValueError('Explicit unexecuted3000 public data plan required')
    sources=plan.get('sources')
    if not isinstance(sources,dict) or not sources or any(role.state.sha(p)!=h for p,h in sources.items()):
        raise RuntimeError('Complete fresh data-plan source closure drift before imports')
    role.check_fresh_origins()
    import language_trial
    factor,_=language_trial.verify(plan)
    cfg=plan['config'];optimizer=cfg.get('optimizer');rate=optimizer.get('learningRate') if isinstance(optimizer,dict) else None
    if type(cfg.get('updates')) is not int or cfg['updates']!=3000 or type(rate) is not float or rate!=.0001 or 'inputProfile' in cfg:
        raise ValueError('Fresh unprofiled3000 plan at rate0.0001 required')
    manifest_path=Path(plan['corpus'])/'manifest.json'
    if role.state.sha(manifest_path)!=plan['corpusManifestSha256']:
        raise ValueError('Bound fresh data manifest required')
    manifest=role.probe.read(manifest_path)
    import ontology_contrast as contrast
    contrast.validate_manifest(manifest)
    files=manifest.get('sourceFiles')
    if not isinstance(files,dict) or any(not isinstance(files.get(k),str) or len(files[k])!=64 for k in ['training.jsonl','development.jsonl']):
        raise ValueError('Original training/development source bindings required')
    if files['development.jsonl']!=contrast.DEVELOPMENT_SHA256:
        raise ValueError('Every original3000 development byte required')
    expected={'sourceTrainingRows':12000,'retainedRows':15000,'additionRows':1472,
              'originalTrainingSha256':files['training.jsonl'],'retainedTrainingSha256':contrast.RETAINED_SHA256,
              'developmentSha256':files['development.jsonl']}
    contrast.validate_retention(manifest.get('retention'),expected)
    return plan,factor


def construct(data_plan_path,data_plan_sha256):
    plan,factor=_plan(data_plan_path,data_plan_sha256)
    sources={**plan['sources'],**{str(HERE/name):role.state.sha(HERE/name) for name in role.LOCAL},
             **{str(HERE/name):role.state.sha(HERE/name) for name in ['fresh_role_training.py','language_trial.py','language_coverage.py','ontology_contrast.py']}}
    study={'version':VERSION,'dataPlan':str(Path(data_plan_path).resolve()),'dataPlanSha256':data_plan_sha256,
           'inputProfile':role.profile.declaration(PROFILE),'sources':sources,'horizons':[3000,4500,6000],
           'referencePolicy':role.REFERENCE_POLICY,'resourceMode':'shared','qualified':False}
    return study,plan,factor


def prepare(data_plan_path,data_plan_sha256,destination):
    dest=Path(destination)
    if dest.exists() or dest.is_symlink():raise FileExistsError('New immutable fresh-data study required')
    study,plan,_=construct(data_plan_path,data_plan_sha256)
    protected=[Path(plan['config'][key]).resolve() for key in ['dataRoot','base']]
    protected += [Path(p).resolve().parent for p in study['sources']]+[Path(data_plan_path).resolve().parent]
    if any(p==dest.resolve() or p in dest.resolve().parents for p in protected):
        raise ValueError('Cannot alter fresh plan/source/data/base/control')
    dest.mkdir(parents=True,exist_ok=False,mode=0o700);role.core.write(dest/'study.json',study)
    return study


def verify(study):
    if (not isinstance(study,dict) or study.get('version')!=VERSION or study.get('qualified') is not False
            or study.get('resourceMode')!='shared' or study.get('horizons')!=[3000,4500,6000]
            or study.get('referencePolicy')!=role.REFERENCE_POLICY
            or not isinstance(study.get('inputProfile'),dict) or study['inputProfile'].get('id')!=PROFILE):
        raise ValueError('Exact fresh-data literal-mentions plan required')
    role.verify_fresh_sources(study)
    current,plan,factor=construct(study['dataPlan'],study['dataPlanSha256'])
    if study!=current:raise RuntimeError('Fresh source/profile/data/base/config identity drift')
    return plan,factor


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['prepare'])
    parser.add_argument('--data-plan',required=True);parser.add_argument('--data-plan-sha',required=True)
    parser.add_argument('--destination',required=True);args=parser.parse_args()
    print(json.dumps(prepare(args.data_plan,args.data_plan_sha,args.destination)))


if __name__=='__main__':main()
