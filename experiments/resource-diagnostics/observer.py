"""Read-only Mac process/mapping metadata. Never imports a model or GPU runtime.

No args, environment, file contents, stacks, corpse forks or memory contents.
No guard is changed. Negative mapping snapshots are UNKNOWN, not CPU proof.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

VERSION = 'mac-resource-metadata.v1'


def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()


def parse_processes(text):
    rows = {}
    for line in text.splitlines():
        match = re.fullmatch(r'\s*(\d+)\s+(\d+)\s+(.+?)\s*', line)
        if not match: continue
        pid, ppid, comm = int(match[1]), int(match[2]), match[3]
        name = Path(comm).name
        candidate = bool(re.search(r'(?i)(?:^|/)(?:python(?:\d+(?:\.\d+)*)?|pypy(?:\d+)?)\s*(?:$|\s)', comm)) or name.lower() in {'ollama_llama_server','llama-server'}
        # comm can itself be a changed process title: never persist its text if
        # it resembles an argument string. Only the requested OS field is read.
        safe_name = name if re.fullmatch(r'[\w.()-]{1,80}', name) else 'opaque-comm'
        rows[pid] = {'pid': pid, 'ppid': ppid, 'comm': safe_name, 'commDigest': sha(comm), 'candidate': candidate}
    return rows


def process_key(row):
    return sha(json.dumps({k: row[k] for k in ['pid','ppid','commDigest']}, sort_keys=True))


def parent_chain(row, rows):
    chain, seen, pid = [], set(), row['ppid']
    while pid in rows and pid not in seen and len(chain) < 5:
        seen.add(pid); parent = rows[pid]
        chain.append({k: parent[k] for k in ['pid','ppid','comm','commDigest']})
        pid = parent['ppid']
    return chain


def path_evidence(path):
    lower = path.lower()
    groups = []
    if '/mlx/' in lower or 'libmlx' in lower: groups.append('mlx-runtime')
    if '/torch/' in lower or 'libtorch' in lower: groups.append('torch-runtime-gpu-capability-unresolved')
    if any(x in lower for x in ['/metal.framework/', '/metalperformanceshaders', '/mpsgraph', 'libmetal.', 'ggml-metal', '/agxmetal', '/coreml.framework/']): groups.append('metal-or-model-accelerator-runtime')
    if any(x in lower for x in ['/jaxlib/', '/tensorflow/', 'libllama', 'libonnxruntime']): groups.append('other-model-runtime-capability-unresolved')
    if re.search(r'\.(?:safetensors|gguf|ggml|onnx|mlmodel|mlmodelc)(?:/|$)', lower): groups.append('model-file-mapping')
    return [{'category': group, 'pathDigest': sha(path)} for group in groups]


def mapped_paths(tool, text):
    if tool == 'lsof':
        return {line[1:] for line in text.splitlines() if line.startswith('n/')}
    if tool == 'vmmap':
        paths = set()
        for line in text.splitlines():
            match = re.search(r'[0-9a-fA-F]{8,16}-[0-9a-fA-F]{8,16}.*?\s(/.*)$', line)
            if match: paths.add(match[1])
        return paths
    raise ValueError('Only mapped-file metadata tools are permitted')


def run_tool(tool, pid):
    commands = {'lsof': ['/usr/sbin/lsof','-nP','-a','-p',str(pid),'-d','txt,mem','-Fn'],
                'vmmap': ['/usr/bin/vmmap','-wide','-noCoalesce',str(pid)]}
    started = time.monotonic()
    try:
        result = subprocess.run(commands[tool], capture_output=True, text=True, timeout=1.0)
        paths = mapped_paths(tool, result.stdout) if len(result.stdout) <= 2_000_000 else set()
        evidence = [v for path in paths for v in path_evidence(path)]
        status = 'complete-snapshot' if result.returncode == 0 and paths else 'unavailable-or-incomplete'
        return {'tool':tool,'status':status,'exitCode':result.returncode,'mappedPathCount':len(paths),
                'evidence':sorted(evidence,key=lambda e:(e['category'],e['pathDigest'])),
                'elapsedMs':(time.monotonic()-started)*1000}
    except (subprocess.TimeoutExpired, OSError) as error:
        return {'tool':tool,'status':'unavailable-or-incomplete','errorType':type(error).__name__,
                'mappedPathCount':0,'evidence':[],'elapsedMs':(time.monotonic()-started)*1000}


def classify(inspections):
    evidence = [item for scan in inspections for item in scan['evidence']]
    if evidence:
        return {'classification':'possibleGPU','hold':True,'reason':'observed GPU/model-capable mapping; not proof of active GPU execution',
                'evidenceClasses':sorted({e['category'] for e in evidence})}
    if len(inspections) != 2 or any(s['status'] != 'complete-snapshot' for s in inspections):
        reason = 'mapping inspection incomplete/denied/process vanished'
    else:
        reason = 'no observed GPU/model mapping at snapshot; no positive CPU-only source attestation'
    return {'classification':'unknown','hold':True,'reason':reason,'evidenceClasses':[]}


def inspect(row):
    scans = [run_tool(tool,row['pid']) for tool in ['lsof','vmmap']]
    return {'process':{k:row[k] for k in ['pid','ppid','comm','commDigest']},'processKey':process_key(row),
            'inspections':scans,**classify(scans)}


def observe(destination, duration=120., interval=.2):
    if not 1 <= duration <= 300 or not .1 <= interval <= 5: raise ValueError('Bounded CPU observation required')
    root = Path(destination); root.mkdir(parents=True,exist_ok=False)
    import os
    own_pid = os.getpid(); started = time.monotonic()
    records, seen, active, futures = [], {}, set(), {}
    def write(record):
        record = {'observedAtUnix':time.time(),**record}
        records.append(record)
        with (root/'events.jsonl').open('a') as stream: stream.write(json.dumps(record,sort_keys=True)+'\n');stream.flush()
    write({'event':'observer-start','version':VERSION,'ownedObserverPid':own_pid,'durationSeconds':duration,'intervalSeconds':interval,
           'readScope':['ps pid/ppid/comm','lsof mapped txt/mem path metadata','vmmap mapped region paths'],
           'forbiddenReads':['args','environment','file contents','memory contents','stacks'],
           'guardChanged':False,'modelImports':0,'rawPathsPersisted':False})
    with ThreadPoolExecutor(max_workers=2) as pool:
        while time.monotonic()-started < duration:
            tick = time.monotonic()
            try:
                result = subprocess.run(['/bin/ps','-axo','pid=,ppid=,comm='],capture_output=True,text=True,timeout=1)
                if result.returncode != 0: raise RuntimeError('ps failed')
                inventory = parse_processes(result.stdout)
            except (OSError,subprocess.TimeoutExpired,RuntimeError) as failure:
                write({'event':'process-inventory-unavailable','errorType':type(failure).__name__}); inventory={}
            candidates = {process_key(r):r for r in inventory.values() if r['candidate'] and r['pid'] != own_pid}
            for key,row in candidates.items():
                if key not in active:
                    write({'event':'candidate-appeared','process':{k:row[k] for k in ['pid','ppid','comm','commDigest']},'processKey':key,'parents':parent_chain(row,inventory)})
                if key not in futures and (key not in seen or tick-seen[key] >= 2.):
                    futures[key]=pool.submit(inspect,row);seen[key]=tick
            for key in active-candidates.keys():write({'event':'candidate-not-seen','processKey':key})
            active=set(candidates)
            for key,work in list(futures.items()):
                if work.done():
                    write({'event':'mapping-inspection',**work.result()});del futures[key]
            time.sleep(max(0.,interval-(time.monotonic()-tick)))
        for work in futures.values():write({'event':'mapping-inspection',**work.result()})
    scans=[r for r in records if r['event']=='mapping-inspection']
    summary={'version':VERSION,'durationSeconds':time.monotonic()-started,'observerPid':own_pid,
             'candidateAppearances':sum(r['event']=='candidate-appeared' for r in records),'mappingInspections':len(scans),
             'possibleGPU':sum(r['classification']=='possibleGPU' for r in scans),'unknown':sum(r['classification']=='unknown' for r in scans),
             'cpuProven':0,'guardChanged':False,'modelImports':0,
             'limitations':['snapshot paths cannot prove active GPU usage or permanent CPU-only behavior','polling may miss sub-interval processes; vanished or denied processes remain unknown','pid/ppid/comm do not supply a process birth token; no durable CPU allowlist is inferred','shared-cache/runtime coverage is incomplete; negative mappings never authorize continuation','no arguments/environment/file or memory contents were requested; only classified path hashes retained']}
    (root/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    return summary


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('destination');parser.add_argument('--duration',type=float,default=120.);parser.add_argument('--interval',type=float,default=.2)
    args=parser.parse_args();print(json.dumps(observe(args.destination,args.duration,args.interval)),flush=True)
