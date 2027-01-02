"""Read-only, CPU-only preflight of an exact matched flow-language trial pair."""
import argparse
from collections import Counter
from pathlib import Path

import language_trial as trial

VERSION = 'public-paired-flow-trial.v1'
STUDY_FACTOR_KEYS = {'corpus', 'corpusManifestSha256', 'config'}


def preflight(control_path, control_sha, candidate_path, candidate_sha, *, require_unstarted=True):
    paths = [Path(p).resolve() for p in (control_path, candidate_path)]
    if paths[0].parent == paths[1].parent:
        raise ValueError('Distinct immutable arm directories required')
    studies = []
    for path, expected in zip(paths, (control_sha, candidate_sha)):
        if path.name != 'study.json' or trial.sha(path) != expected:
            raise ValueError('Exact immutable arm study hash required')
        if require_unstarted and any((path.parent / name).exists() or (path.parent / name).is_symlink()
               for phase in trial.LIMITS
               for name in (phase, phase + '-execution.json', phase + '-config.json',
                            phase + '-admission.json', phase + '-resources.jsonl')):
            raise ValueError('Pair must be checked before any arm execution')
        study = trial.read(path)
        f, coverage = trial.verify(study)
        studies.append(study)
    control, candidate = studies
    if ({k:v for k,v in control.items() if k not in STUDY_FACTOR_KEYS}
            != {k:v for k,v in candidate.items() if k not in STUDY_FACTOR_KEYS}):
        raise ValueError('Matched model, source, checkpoint and declared schedule required')
    if ({k:v for k,v in control['config'].items() if k not in trial.DATA_KEYS}
            != {k:v for k,v in candidate['config'].items() if k not in trial.DATA_KEYS}):
        raise ValueError('Matched non-data training configuration required')
    roots = [Path(s['corpus']) for s in studies]
    manifests = [trial.read(root / 'manifest.json') for root in roots]
    if [m['variant'] for m in manifests] != ['additive-binding', 'flow-language-contrast']:
        raise ValueError('Exact additive control and direction contrast required')
    if (manifests[0]['sourceFiles'] != manifests[1]['sourceFiles']
            or manifests[0]['files']['development.jsonl'] != manifests[1]['files']['development.jsonl']):
        raise ValueError('Matched source inventory and byte-identical development required')
    if (roots[0] / 'development.jsonl').read_bytes() != (roots[1] / 'development.jsonl').read_bytes():
        raise ValueError('Development bytes differ')
    rows = [f.training.read_rows(root / 'training.jsonl') for root in roots]
    if len(rows[0]) != len(rows[1]):
        raise ValueError('Training row counts differ')
    active = Counter()
    changed = Counter()
    modes = Counter()
    for a, b in zip(*rows):
        gold = a['goldFields']
        mode, flow = gold['mode'], gold['flow']
        modes[mode] += 1
        expected_change = mode == 'act' and active[flow] % 2 == 0
        if mode == 'act':
            active[flow] += 1
        if not expected_change:
            if a != b:
                raise ValueError('Unselected training row changed')
            continue
        if ({k:v for k,v in a.items() if k not in {'packet','constructionFamily'}}
                != {k:v for k,v in b.items() if k not in {'packet','constructionFamily'}}):
            raise ValueError('Matched row identity and supervision required')
        pa, pb = a['packet'], b['packet']
        if ({k:v for k,v in pa.items() if k not in {'context','requestId'}}
                != {k:v for k,v in pb.items() if k not in {'context','requestId'}}):
            raise ValueError('Matched packet menu required')
        ca, cb = coverage.body(pa['context']), coverage.body(pb['context'])
        if ({k:v for k,v in ca.items() if k != 'originalRequest'}
                != {k:v for k,v in cb.items() if k != 'originalRequest'}
                or ca['originalRequest'] == cb['originalRequest']
                or pa['requestId'] == pb['requestId']):
            raise ValueError('Only selected request surface may differ')
        changed[flow] += 1
    if not changed or set(changed) != set(active):
        raise ValueError('Every active direction needs a matched contrast')
    config = control['config']
    plan = f.training.plan_batches(len(rows[0]), config['updates'], config['batchSize'], config['seed'])
    scheduled_rows = sum(map(len, plan))
    batch_ids = [[rows[0][i]['id'] for i in batch] for batch in plan]
    if batch_ids != [[rows[1][i]['id'] for i in batch] for batch in plan]:
        raise ValueError('Matched scheduled row identities required')
    for path, expected in zip(paths, (control_sha, candidate_sha)):
        if trial.sha(path) != expected:
            raise ValueError('Arm study changed during preflight')
    return {
        'version': VERSION, 'qualified': False, 'modelCalls': 0,
        'trainingUpdatesExecuted': 0, 'privateHoldoutRead': False,
        'armStudySha256': [control_sha, candidate_sha],
        'trainingSha256': [m['files']['training.jsonl'] for m in manifests],
        'developmentSha256': manifests[0]['files']['development.jsonl'],
        'plannedUpdatesPerArm': control['trainingUpdates'],
        'scheduledRowsPerArm': scheduled_rows, 'batchRowIdsSha256': f.protocol.digest(batch_ids),
        'rowsPerArm': len(rows[0]), 'modeCounts': dict(modes),
        'activeDirectionCounts': dict(active), 'changedDirectionCounts': dict(changed),
        'preflightOnly': True,
    }


def verify_receipt(path, expected_sha, control_path, control_sha, candidate_path, candidate_sha):
    if trial.sha(path) != expected_sha:
        raise ValueError('Exact sealed pair receipt required')
    receipt = trial.read(path)
    if receipt != preflight(control_path, control_sha, candidate_path, candidate_sha, require_unstarted=False):
        raise ValueError('Paired trial receipt drift')
    if trial.sha(path) != expected_sha:
        raise ValueError('Pair receipt changed during verification')
    return receipt


def main():
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['control', 'control-sha', 'candidate', 'candidate-sha']:
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    print(json.dumps(preflight(args.control, args.control_sha, args.candidate, args.candidate_sha),
                     sort_keys=True))


if __name__ == '__main__':
    main()
