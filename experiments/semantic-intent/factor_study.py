"""Additive public-development ablations. Importing performs no model/GPU work.

Original pilot sources/checkpoints stay byte-identical. This outer study records
its own source identity, explicit window and every arm; it never fits confidence.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import evaluate_checkpoint as evaluation
import protocol
import training

VERSION="public-semantic-factor-study.v1"
HERE=Path(__file__).resolve().parent
OBSERVER=HERE.parent/"resource-diagnostics/observer.py"


def source_paths():
    return sorted(set(str(Path(p).resolve()) for p in [*training.SOURCE_FILES,Path(evaluation.__file__),Path(__file__),OBSERVER]))


def hash_sources(paths):
    if not paths:
        raise ValueError("Complete source inventory required")
    return {str(Path(p).resolve()):training.sha(p) for p in paths}


def verify_sources(sealed):
    if not isinstance(sealed,dict) or not sealed:
        raise RuntimeError("Missing study source identity")
    try:
        if any(not isinstance(v,str) or len(v)!=64 or training.sha(k)!=v for k,v in sealed.items()):
            raise RuntimeError("Study source drift")
    except OSError as failure:
        raise RuntimeError("Study source unavailable") from failure


def pad_future(packed,cap,bucket=32):
    if type(cap) is not int or not 1<=cap<=protocol.MAX_TOKENS or type(bucket) is not int or bucket!=32 or not isinstance(packed,dict):
        raise ValueError("Declared unchanged token cap and32bucket required")
    tokens,positions=packed.get("tokens"),packed.get("positions")
    if not isinstance(tokens,list) or not 0<len(tokens)<=cap or any(type(t) is not int or t<0 for t in tokens) or not isinstance(positions,list) or not positions or any(type(p) is not int or not 0<=p<len(tokens) for p in positions):
        raise ValueError("Complete original query tokens/positions required")
    size=min(cap,bucket*math.ceil(len(tokens)/bucket));out=copy.deepcopy(packed)
    out.update(tokens=tokens+[0]*(size-len(tokens)),encodedTokens=len(tokens),paddingTokens=size-len(tokens),preparedTokens=size)
    return out


def compare_pair(control,padded,tolerance=1e-4):
    if type(tolerance) not in (int,float) or not math.isfinite(tolerance) or tolerance<0:
        raise ValueError("Finite predeclared comparison tolerance required")
    a,b=control.get("scores"),padded.get("scores")
    valid=isinstance(a,list) and isinstance(b,list) and bool(a) and len(a)==len(b) and all(type(v) in (int,float) and math.isfinite(v) for v in a+b)
    difference=max(abs(x-y) for x,y in zip(a,b)) if valid else None
    complete=all(type(r.get("actualBackbonePythonForwards")) is int and r["actualBackbonePythonForwards"]==1 and r.get("error") is None and r.get("selected") is not None and r.get("rawIntent") is not None for r in [control,padded])
    same=complete and valid and difference<=tolerance and control.get("selected")==padded.get("selected") and control.get("rawIntent")==padded.get("rawIntent")
    return {"compatible":bool(same),"maxAbsoluteScoreDifference":difference,"semanticQualified":False,"independentSamples":0}


def extended_training_config(control):
    if not isinstance(control,dict) or control.get("version")!=training.VERSION or any(type(control.get(k)) is not int for k in ["updates","batchSize","seed"]) or control.get("updates")!=200 or control.get("batchSize")!=4 or control.get("seed")!=17 or control.get("optimizer")!=training.OPTIMIZER or control.get("evaluateDevelopment") is not False:
        raise ValueError("Exact original control schedule/optimizer required")
    result=copy.deepcopy(control);result["updates"]=3000;return result


def validate_window(window,now_ms):
    keys={"id","approvalRef","confirmed","startUtcMs","endUtcMs"}
    if not isinstance(window,dict) or set(window)!=keys or window["confirmed"] is not True or any(not isinstance(window[k],str) or not 0<len(window[k])<=200 for k in ["id","approvalRef"]):
        raise ValueError("Explicit confirmed current exclusive window required")
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in [now_ms,window["startUtcMs"],window["endUtcMs"]]) or not 0<=window["startUtcMs"]<=now_ms<window["endUtcMs"]:
        raise ValueError("Exclusive window is not currently valid")
    return window["endUtcMs"]-now_ms


def inventory():
    spec=importlib.util.spec_from_file_location("factor_metadata_observer",OBSERVER);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    result=subprocess.run(["/bin/ps","-axo","pid=,ppid=,comm="],capture_output=True,text=True,timeout=2,check=True)
    return module.parse_processes(result.stdout)


def stop_owned(child):
    # Popen owns the unreaped child and its new session; unrelated jobs are never signalled.
    for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGKILL]:
        if child.poll() is not None:return
        os.killpg(child.pid,sig)
        try:child.wait(timeout=5);return
        except subprocess.TimeoutExpired:pass
    raise RuntimeError("Owned worker did not stop")


def run_guarded(command,window,sealed,clock=time.time,monotonic=time.monotonic,starter=subprocess.Popen,processes=inventory,sleep=time.sleep):
    window=copy.deepcopy(window);start_wall=clock()*1000;remaining=validate_window(window,start_wall);verify_sources(sealed)
    initial=processes()
    if any(r["candidate"] and r["pid"]!=os.getpid() for r in initial.values()):return {"status":"stopped","reason":"foreign-resource-process","workerStarted":False}
    deadline=monotonic()+remaining/1000;child=starter(command,start_new_session=True)
    reason=None;last_wall=start_wall
    try:
        while True:
            now=clock()*1000
            if now<last_wall or now>=window["endUtcMs"] or monotonic()>=deadline:reason="resource-window-ended";break
            last_wall=now
            rows=processes()
            if any(r["candidate"] and r["pid"] not in {os.getpid(),child.pid} for r in rows.values()):reason="foreign-resource-process";break
            code=child.poll()
            if code is not None:
                verify_sources(sealed)
                return {"status":"finished" if code==0 else "failed","exitCode":code,"workerStarted":True,"qualified":False}
            sleep(.2)
    except Exception as failure:reason="guard-failure:"+type(failure).__name__
    finally:
        if child.poll() is None:stop_owned(child)
    return {"status":"failed" if reason.startswith("guard-failure:") else "stopped","reason":reason,"exitCode":child.poll(),"workerStarted":True,"qualified":False}


def write_json(path,value):
    path.write_text(json.dumps(value,indent=2)+"\n");path.chmod(0o600)


def prepare(checkpoint,destination):
    root=Path(checkpoint).resolve();config=json.loads((root/"config.json").read_text());admission=json.loads((root/"admission.json").read_text())
    training.verify_admission(config,admission)
    metadata=json.loads((root/"checkpoint-metadata.json").read_text())
    if training.sha(root/"model.safetensors")!=metadata["modelSha256"] or json.loads((root/"completion.json").read_text()).get("checkpointWritten") is not True:
        raise RuntimeError("Complete original checkpoint required")
    extended_training_config(config)
    # Pure original checkpoint verification confers no resource permission.
    evaluation.verify(config,development_admission(config,admission["baseFiles"],root,{"id":"cpu-metadata-only-not-resource-authority"}),root)
    data=Path(config["dataRoot"]);train=training.read_rows(data/"training.jsonl");dev=training.read_rows(data/"development.jsonl");training.verify_split(train,dev)
    if len(train)!=12000 or len(dev)!=3000:
        raise RuntimeError("Original full public partitions required")
    if training.plan_batches(12000,3000,4,17)[:200]!=json.loads((root/"batch-plan.json").read_text()):
        raise RuntimeError("Original batch prefix changed")
    dest=Path(destination).resolve();dest.mkdir(parents=True,exist_ok=False)
    declaration={"version":VERSION,"checkpoint":str(root),"originalConfig":config,"originalAdmission":admission,"originalMetadataSha256":training.sha(root/"checkpoint-metadata.json"),"originalWeightsSha256":metadata["modelSha256"],"sources":hash_sources(source_paths()),"diagnosticRows":8,"paddingBucket":32,"scoreTolerance":1e-4,"extendedUpdates":3000,"resourceWindow":"pending","qualified":False}
    write_json(dest/"study.json",declaration);return declaration


def verify_study(study,window):
    if study.get("version")!=VERSION or study.get("diagnosticRows")!=8 or study.get("paddingBucket")!=32 or study.get("scoreTolerance")!=1e-4 or study.get("extendedUpdates")!=3000 or study.get("qualified") is not False:
        raise RuntimeError("Exact predeclared study required")
    validate_window(window,time.time()*1000);verify_sources(study["sources"])
    if study["sources"]!=hash_sources(source_paths()):
        raise RuntimeError("Incomplete study runtime source closure")
    root=Path(study["checkpoint"])
    if training.sha(root/"model.safetensors")!=study["originalWeightsSha256"] or training.sha(root/"checkpoint-metadata.json")!=study["originalMetadataSha256"]:
        raise RuntimeError("Original checkpoint drift")
    training.verify_admission(study["originalConfig"],study["originalAdmission"])


def development_admission(config,base_files,checkpoint,window):
    return {"purpose":"public-semantic-factor-development","resourceAdmissionId":window["id"],"sourceFiles":evaluation.sources(),"sourceDigest":protocol.digest(evaluation.sources()),"configDigest":protocol.digest(config),"dataDigest":protocol.digest(config["dataFiles"]),"baseFiles":base_files,"checkpointMetadataSha256":training.sha(Path(checkpoint)/"checkpoint-metadata.json"),"checkpointWeightsSha256":training.sha(Path(checkpoint)/"model.safetensors")}


def load_runtime(config,admission,root,meta,*,factory=None):
    spec=importlib.util.spec_from_file_location("audited_padding_control",training.FACTORY if factory is None else factory);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    model,tokenizer=module.build_scorer(config["variant"],{k:admission[k] for k in ["sourceDigest","dataDigest","resourceAdmissionId"]},config["base"],config["seed"])
    import mlx.core as mx
    from mlx.utils import tree_flatten
    expected=dict(tree_flatten(model.trainable_parameters()));weights=mx.load(str(root/"model.safetensors"))
    evaluation.validate_weights(expected,weights,meta["initialTrainableKeys"],lambda p:bool(mx.all(mx.isfinite(p)).item()))
    model.load_weights(list(weights.items()),strict=False);model.eval();mx.eval(model.parameters())
    class Runtime:
        backend="mlx-public-development"
        def __init__(self):self.tokenizer=tokenizer
        def score(self,prepared,positions):
            counter=None
            try:
                with training.BackboneCounter(model.backbone.model) as counter:
                    values=model(mx.array([prepared["tokens"]]),mx.array([positions]),mx.array([[True]*len(positions)]));mx.eval(values)
                return {"scores":values[0,:len(positions)].tolist(),"actualBackbonePythonForwards":counter.count}
            except Exception as failure:
                raise evaluation.ForwardFailure(str(failure),counter.count if counter is not None else None) from failure
        def close(self):
            nonlocal model
            del model;mx.clear_cache()
    return Runtime()


def diagnostic(study,window,destination,loader=None):
    verify_study(study,window);config=study["originalConfig"];root=Path(study["checkpoint"])
    admission=development_admission(config,study["originalAdmission"]["baseFiles"],root,window);meta=evaluation.verify(config,admission,root)
    dest=Path(destination);dest.mkdir(parents=True,exist_ok=False);write_json(dest/"admission.json",admission)
    runtime=(loader or load_runtime)(config,admission,root,meta)
    try:
        rows=training.read_rows(Path(config["dataRoot"])/"development.jsonl")[:study["diagnosticRows"]];outputs={};summaries={}
        for arm in ["control","padded"]:
            records=[];accounting={}
            def forward(packed):
                accounting.clear();prepared=pad_future(packed,config["maxTokens"]) if arm=="padded" else {**packed,"encodedTokens":len(packed["tokens"]),"paddingTokens":0,"preparedTokens":len(packed["tokens"])}
                accounting.update(encodedTokens=prepared["encodedTokens"],paddingTokens=prepared["paddingTokens"],preparedTokens=prepared["preparedTokens"],processedTokens=None)
                result=runtime.score(prepared,packed["positions"])
                accounting["processedTokens"]=prepared["preparedTokens"] if type(result.get("actualBackbonePythonForwards")) is int and result["actualBackbonePythonForwards"]==1 else None
                return result
            def write(record):
                result={**record,"studyArm":arm,"computeAccounting":dict(accounting),"independentSamples":0};records.append(result);accounting.clear()
                with (dest/(arm+".jsonl")).open("a") as stream:stream.write(protocol.canonical(result)+"\n");stream.flush()
            summaries[arm]=evaluation.evaluate_rows(rows,runtime.tokenizer,forward,write);outputs[arm]=records
        pairs=[compare_pair(a,b,study["scoreTolerance"]) for a,b in zip(outputs["control"],outputs["padded"])]
        result={"arms":summaries,"pairs":pairs,"allPaddingCompatible":len(pairs)==8 and all(p["compatible"] for p in pairs),"qualified":False,"independentSamples":0,"backend":runtime.backend,"scope":"correlated public development padding diagnostic; no host SLA or confidence fit"};write_json(dest/"summary.json",result);return result
    finally:runtime.close()


def worker(study,window,arm,destination):
    verify_study(study,window)
    if arm=="A":return diagnostic(study,window,destination)
    config=extended_training_config(study["originalConfig"]);base={**study["originalAdmission"],"resourceAdmissionId":window["id"],"configDigest":protocol.digest(config)}
    if arm=="B":return training.run_training(config,base,destination)
    if arm=="B-evaluate":
        checkpoint=Path(destination).parent/"B";return evaluation.run(config,development_admission(config,base["baseFiles"],checkpoint,window),checkpoint,destination)
    raise ValueError("Declared study arm required")


def main():
    parser=argparse.ArgumentParser();parser.add_argument("phase",choices=["prepare","run","worker"]);parser.add_argument("--checkpoint");parser.add_argument("--destination");parser.add_argument("--study");parser.add_argument("--window");parser.add_argument("--expected-study-sha");parser.add_argument("--arm",choices=["A","B","B-evaluate"])
    args=parser.parse_args()
    if args.phase=="prepare":
        if not args.checkpoint or not args.destination:parser.error("checkpoint/destination required")
        result=prepare(args.checkpoint,args.destination);print(json.dumps({"prepared":True,"qualified":False,"sourceDigest":protocol.digest(result["sources"])}));return
    if not args.study or not args.window or not args.arm:parser.error("sealed study, confirmed window and arm required")
    study_path=Path(args.study).resolve()
    if args.phase=="worker" and (not args.expected_study_sha or training.sha(study_path)!=args.expected_study_sha):parser.error("Original immutable study binding required")
    study=json.loads(study_path.read_text());window=json.loads(Path(args.window).read_text());verify_study(study,window)
    destination=study_path.parent/args.arm
    if args.phase=="worker":result=worker(study,window,args.arm,destination)
    else:
        execution=study_path.parent/(args.arm+"-execution.json")
        if execution.exists() or destination.exists():parser.error("New immutable epoch required; prior execution/output is retained")
        write_json(execution,{"status":"running","arm":args.arm,"studySha256":training.sha(study_path),"qualified":False})
        command=[sys.executable,str(Path(__file__).resolve()),"worker","--study",str(study_path),"--window",str(Path(args.window).resolve()),"--arm",args.arm,"--expected-study-sha",training.sha(study_path)]
        result=run_guarded(command,window,study["sources"]);write_json(study_path.parent/(args.arm+"-execution.json"),result)
    print(json.dumps(result))
    if result.get("status") in ["stopped","failed"]:
        raise SystemExit(1)


if __name__=="__main__":main()
