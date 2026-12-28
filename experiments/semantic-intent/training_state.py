"""Atomic full-AdamW snapshots. Importing never imports a model or array library."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

VERSION='full-adamw-state.v1'
FILES={'state.safetensors','metadata.json','updates.jsonl','manifest.json'}
MAX_BYTES=1024*1024*1024


def canonical(value):return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def digest(value):return hashlib.sha256(canonical(value).encode()).hexdigest()


def _path(path,root):
    root=Path(root);dest=Path(path)
    if root.is_symlink() or not root.is_dir():raise ValueError('Existing private snapshot root required')
    relative=None;base=None
    for candidate in [root.absolute(),root.resolve()]:
        try:relative=dest.absolute().relative_to(candidate);base=candidate;break
        except ValueError:pass
    if relative is None:raise ValueError('Snapshot must stay under its admitted root')
    if not relative.parts or any(p in ['.','..'] for p in relative.parts):raise ValueError('Snapshot child path required')
    at=base
    for part in relative.parts:
        at=at/part
        if at.is_symlink():raise ValueError('Snapshot paths cannot contain symlinks')
    return base/relative


def _signature(value):
    shape=list(value.shape);dtype=str(value.dtype)
    if len(shape)>8 or any(type(x) is not int or not 0<x<=1000000 for x in shape) or not 0<len(dtype)<=64:
        raise ValueError('Bounded tensor signature required')
    return {'shape':shape,'dtype':dtype}


def _journal(journal,step,target,plan):
    if type(step) is not int or type(target) is not int or not 1<=step<=target<=100000 or len(journal)!=step or len(plan)<step:
        raise ValueError('Exact committed cursor and complete journal required')
    for i,row in enumerate(journal):
        if (not isinstance(row,dict) or type(row.get('update')) is not int or row['update']!=i+1 or row.get('rowIds')!=plan[i]
                or type(row.get('actualBackbonePythonForwards')) is not int or row['actualBackbonePythonForwards']!=1):raise ValueError('Committed batch/forward history changed')
    canonical(journal)


def _sync(path):
    fd=os.open(str(path),os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)


def _write(path,text):
    with Path(path).open('x') as stream:
        os.fchmod(stream.fileno(),0o600);stream.write(text);stream.flush();os.fsync(stream.fileno())


def commit(directory,*,contract,parameters,moments,rng,step,target,journal,plan,save_arrays,is_finite,allowed_root):
    dest=_path(directory,allowed_root)
    if dest.exists():raise FileExistsError('Preserve immutable snapshot')
    _journal(journal,step,target,plan);canonical(contract)
    keys=list(parameters)
    if not 0<len(keys)<=4096 or any(not isinstance(k,str) or not 0<len(k)<=512 for k in keys) or set(moments)!=set(keys) or not isinstance(rng,(list,tuple)) or not 1<=len(rng)<=16:
        raise ValueError('Complete parameters, moments and PRNG required')
    arrays={}
    for i,key in enumerate(keys):
        values=moments[key]
        if not isinstance(values,(list,tuple)) or len(values)!=2:raise ValueError('Both AdamW moments required')
        expected=_signature(parameters[key])
        for prefix,value in [('p',parameters[key]),('m',values[0]),('v',values[1])]:
            if _signature(value)!=expected or not is_finite(value):raise ValueError('Invalid parameter/moment tensor')
            arrays[prefix+str(i)]=value
    for i,value in enumerate(rng):
        _signature(value)
        if not is_finite(value):raise ValueError('Invalid PRNG tensor')
        arrays['r'+str(i)]=value
    meta={'version':VERSION,'contract':contract,'step':step,'target':target,'parameterKeys':keys,'rngCount':len(rng),
          'tensorSpecs':{k:_signature(v) for k,v in arrays.items()},'journalDigest':digest(journal)}
    dest.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    lock_flags=os.O_CREAT|os.O_RDWR|getattr(os,'O_NOFOLLOW',0)
    lock=os.open(str(dest.parent/'.publish-lock'),lock_flags,0o600);temp=None
    try:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if dest.exists():raise FileExistsError('Preserve immutable snapshot')
        temp=Path(tempfile.mkdtemp(prefix='.state-',dir=dest.parent));temp.chmod(0o700)
        save_arrays(temp/'state.safetensors',arrays)
        file=temp/'state.safetensors'
        if file.is_symlink() or not file.is_file() or not 0<file.stat().st_size<=MAX_BYTES:raise ValueError('Complete regular tensor file required')
        file.chmod(0o600);_sync(file)
        _write(temp/'metadata.json',canonical(meta)+'\n')
        _write(temp/'updates.jsonl',''.join(canonical(row)+'\n' for row in journal))
        manifest={'version':VERSION,'files':{name:sha(temp/name) for name in sorted(FILES-{'manifest.json'})}}
        _write(temp/'manifest.json',canonical(manifest)+'\n');_sync(temp)
        seal=sha(temp/'manifest.json')
        if dest.exists():raise FileExistsError('Preserve immutable snapshot')
        os.replace(temp,dest);temp=None;_sync(dest.parent);return seal
    finally:
        if temp is not None:shutil.rmtree(temp)
        os.close(lock)


def restore(directory,*,expected_sha,contract,expected_parameters,expected_rng,plan,load_arrays,is_finite,allowed_root):
    root=_path(directory,allowed_root)
    if not isinstance(expected_sha,str) or not re.fullmatch('[0-9a-f]{64}',expected_sha) or not root.is_dir() or {p.name for p in root.iterdir()}!=FILES:
        raise ValueError('Bound expected manifest and exact snapshot inventory required')
    if any(p.is_symlink() or not p.is_file() or not 0<p.stat().st_size<=MAX_BYTES for p in root.iterdir()):raise ValueError('Bounded regular snapshot files required')
    if sha(root/'manifest.json')!=expected_sha:raise ValueError('Snapshot manifest drift')
    if (root/'metadata.json').stat().st_size>1024*1024 or (root/'updates.jsonl').stat().st_size>128*1024*1024:raise ValueError('Bounded snapshot metadata required')
    manifest=json.loads((root/'manifest.json').read_text())
    if set(manifest)!={'version','files'} or manifest['version']!=VERSION or set(manifest['files'])!=FILES-{'manifest.json'} or any(sha(root/name)!=value for name,value in manifest['files'].items()):
        raise ValueError('Snapshot file identity drift')
    meta=json.loads((root/'metadata.json').read_text());journal=[json.loads(line) for line in (root/'updates.jsonl').read_text().splitlines()]
    fields={'version','contract','step','target','parameterKeys','rngCount','tensorSpecs','journalDigest'}
    if set(meta)!=fields or meta['version']!=VERSION or meta['contract']!=contract or meta['parameterKeys']!=list(expected_parameters) or type(meta['rngCount']) is not int or meta['rngCount']!=len(expected_rng) or not 1<=meta['rngCount']<=16 or meta['journalDigest']!=digest(journal):
        raise ValueError('Snapshot contract, parameters, runtime, RNG or journal drift')
    _journal(journal,meta['step'],meta['target'],plan)
    specs={}
    for i,value in enumerate(expected_parameters.values()):
        for prefix in ['p','m','v']:specs[prefix+str(i)]=_signature(value)
    for i,value in enumerate(expected_rng):specs['r'+str(i)]=_signature(value)
    if specs!=meta['tensorSpecs']:raise ValueError('Snapshot tensor descriptors changed')
    arrays=load_arrays(root/'state.safetensors')
    if not isinstance(arrays,dict) or set(arrays)!=set(specs) or any(_signature(v)!=specs[k] or not is_finite(v) for k,v in arrays.items()):
        raise ValueError('Snapshot tensor keys/shapes/dtypes/finiteness changed')
    keys=meta['parameterKeys']
    return {'step':meta['step'],'target':meta['target'],'journal':journal,'parameters':{k:arrays['p'+str(i)] for i,k in enumerate(keys)},
            'moments':{k:(arrays['m'+str(i)],arrays['v'+str(i)]) for i,k in enumerate(keys)},'rng':[arrays['r'+str(i)] for i in range(meta['rngCount'])]}
