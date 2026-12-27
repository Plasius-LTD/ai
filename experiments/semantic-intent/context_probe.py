"""Sealed, opt-in paired diagnostics; importing loads no experiment/model code."""
import argparse
from collections import Counter
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import re
import sys
import time

VERSION = "public-context-probe.v2"
PROFILES = ("authorization-context.v1", "field-context.v1")
ARMS = ("control", *PROFILES)
HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + "\n")
    Path(path).chmod(0o600)


def resource_guard():
    spec = importlib.util.spec_from_file_location("observed_shared_resource_guard", HERE / "shared_resource_guard.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def legacy_study(path, expected):
    if not isinstance(expected, str) or not re.fullmatch("[0-9a-f]{64}", expected) or sha(path) != expected:
        raise ValueError("Immutable original study binding required")
    legacy = read(path)
    if legacy.get("version") != "public-semantic-factor-study.v1" or legacy.get("qualified") is not False:
        raise ValueError("Original unqualified study required")
    sources = legacy.get("sources")
    if not isinstance(sources, dict) or len(sources) != 8 or any(sha(p) != value for p, value in sources.items()):
        raise RuntimeError("Original complete source closure drift")
    return legacy


def dependencies(legacy, profile_module):
    roots = [Path(p).resolve().parent for p in legacy["sources"] if Path(p).name == "factor_study.py"]
    if len(roots) != 1 or Path(profile_module).resolve() != HERE / "context_profiles.py":
        raise ValueError("Verified frozen dependencies and adjacent reviewed profile module required")
    root = roots[0]
    for name in ["domain", "protocol", "dataset", "training", "evaluate_checkpoint", "factor_study"]:
        cached = sys.modules.get(name)
        if cached is not None and Path(getattr(cached, "__file__", "")).resolve() != root / (name + ".py"):
            raise RuntimeError("Conflicting cached dependency; use a fresh process")
    if not sys.path or sys.path[0] != str(root):
        sys.path.insert(0, str(root))
    factor = importlib.import_module("factor_study")
    spec = importlib.util.spec_from_file_location("sealed_probe_context_profiles", profile_module)
    profiles = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(profiles)
    return factor, profiles


def construct(legacy_path, expected_legacy_sha, checkpoint, baseline, profile_module, datasets):
    legacy = legacy_study(legacy_path, expected_legacy_sha)
    factor, profiles = dependencies(legacy, profile_module)
    if not isinstance(datasets, dict) or set(datasets) != set(PROFILES):
        raise ValueError("Both declared profiles required")
    config = factor.extended_training_config(legacy["originalConfig"])
    checkpoint, baseline = Path(checkpoint).resolve(), Path(baseline).resolve()
    admission = factor.development_admission(config, legacy["originalAdmission"]["baseFiles"], checkpoint, {"id": "cpu-metadata-only-not-resource-authority"})
    meta = factor.evaluation.verify(config, admission, checkpoint)
    baseline_admission = read(baseline / "admission.json")
    factor.evaluation.verify(config, baseline_admission, checkpoint)
    summary = read(baseline / "summary.json")
    source = factor.training.read_rows(Path(config["dataRoot"]) / "development.jsonl")
    raw = factor.training.read_rows(baseline / "raw.jsonl")
    expected = {"version": factor.evaluation.VERSION, "completeDevelopment": True,
                "expectedDevelopmentRows": len(source), "rows": len(source), "sourceIntegrityAfter": True,
                "checkpointWeightsSha256": admission["checkpointWeightsSha256"],
                "checkpointMetadataSha256": admission["checkpointMetadataSha256"],
                "sourceDigest": baseline_admission["sourceDigest"], "configDigest": admission["configDigest"],
                "dataDigest": admission["dataDigest"], "rawSha256": sha(baseline / "raw.jsonl"), "qualified": False}
    if any(summary.get(k) != v for k, v in expected.items()) or len(raw) != len(source) or len(source) < 60:
        raise ValueError("Complete bound baseline population required before paired probes")
    if any(any(a.get(k) != b[k] for k in ["id", "packet", "goldFields", "goldIntent"]) for a, b in zip(raw, source)):
        raise ValueError("Baseline request or oracle identity drift")
    families = factor.training.dataset.DEV_FAMILIES
    if Counter(r["constructionFamily"] for r in source[:60]) != {k: 10 for k in families}:
        raise ValueError("Fixed first60 must retain all six construction families")
    profile_roots = {}
    for name, path in datasets.items():
        manifest = profiles.verify_prepared(path, config["dataRoot"], config["dataManifestDigest"])
        if manifest["profile"]["id"] != name:
            raise ValueError("Profile identity differs from declared arm")
        profile_roots[name] = {"root": str(Path(path).resolve()), "manifestSha256": sha(Path(path) / "manifest.json")}
    sources = dict(legacy["sources"])
    for name, value in profiles._sources().items():
        path = Path(profile_module).resolve().parent / name
        if sha(path) != value:
            raise RuntimeError("Profile generator source drift")
        sources[str(path)] = value
    sources[str(Path(__file__).resolve())] = sha(__file__)
    sources[str(HERE / "shared_resource_guard.py")] = sha(HERE / "shared_resource_guard.py")
    study = {"version": VERSION, "legacyStudy": str(Path(legacy_path).resolve()), "legacySha256": expected_legacy_sha,
             "checkpoint": str(checkpoint), "baseline": str(baseline),
             "baselineSummarySha256": sha(baseline / "summary.json"), "baselineRawSha256": expected["rawSha256"],
             "profileModule": str(Path(profile_module).resolve()), "profiles": profile_roots,
             "config": config, "checkpointMetadataSha256": admission["checkpointMetadataSha256"],
             "checkpointWeightsSha256": meta["modelSha256"], "sources": sources,
             "rows": 60, "resourceMode": "shared", "resourceAdmission": "pending", "qualified": False}
    return study, factor, profiles


def prepare(legacy_path, expected_legacy_sha, checkpoint, baseline, profile_module, datasets, destination):
    dest = Path(destination)
    if dest.exists() or dest.is_symlink():
        raise FileExistsError("New immutable probe study required")
    study, _, _ = construct(legacy_path, expected_legacy_sha, checkpoint, baseline, profile_module, datasets)
    protected = [Path(study["config"]["dataRoot"]), Path(study["checkpoint"]), Path(study["baseline"])]
    protected += [Path(v["root"]) for v in study["profiles"].values()]
    if any(p == dest.resolve() or p in dest.resolve().parents for p in protected):
        raise ValueError("Probe output cannot alter a source inventory")
    dest.mkdir(parents=True, exist_ok=False, mode=0o700)
    write(dest / "study.json", study)
    return study


def verify(study, window=None):
    if not isinstance(study, dict) or study.get("version") != VERSION or study.get("rows") != 60 or study.get("qualified") is not False:
        raise ValueError("Exact declared unqualified probe required")
    # Check the entire new closure BEFORE importing the profile/dependency code.
    legacy = legacy_study(study["legacyStudy"], study["legacySha256"])
    paths = set(legacy["sources"]) | {str(Path(__file__).resolve())}
    paths |= {str(HERE / name) for name in ["context_profiles.py", "domain.py", "dataset.py", "protocol.py", "training.py"]}
    paths.add(str(HERE / "shared_resource_guard.py"))
    sealed = study.get("sources")
    if not isinstance(sealed, dict) or set(sealed) != paths or any(sha(p) != value for p, value in sealed.items()):
        raise RuntimeError("Complete outer source closure drift before dependency imports")
    current, factor, profiles = construct(study["legacyStudy"], study["legacySha256"], study["checkpoint"], study["baseline"], study["profileModule"], {name: value["root"] for name, value in study["profiles"].items()})
    if current != study:
        raise RuntimeError("Probe source, data, configuration or outcome identity drift")
    if window is not None:
        resource_guard().validate_budget(window, time.time() * 1000)
    return factor, profiles


def diagnostic(study, window, arm, destination, loader=None):
    if arm not in ARMS:
        raise ValueError("Declared paired arm required")
    factor, _ = verify(study, window)
    config = study["config"]
    admission = factor.development_admission(config, read(Path(study["checkpoint"]) / "admission.json")["baseFiles"], study["checkpoint"], window)
    meta = factor.evaluation.verify(config, admission, study["checkpoint"])
    dest = Path(destination); dest.mkdir(parents=True, exist_ok=False, mode=0o700)
    write(dest / "admission.json", {"controlTrainingAdmission": admission, "evaluatedProfile": arm, "study": study, "runBudget":window,"resourceMode":"shared"})
    runtime = None; written = 0
    try:
        runtime = (loader or factor.load_runtime)(config, admission, Path(study["checkpoint"]), meta)
        root = Path(config["dataRoot"] if arm == "control" else study["profiles"][arm]["root"])
        rows = factor.training.read_rows(root / "development.jsonl")[:60]
        accounting = {}
        def forward(packed):
            accounting.clear();accounting["encodedTokens"] = len(packed["tokens"])
            return runtime.score(packed, packed["positions"])
        def record(value):
            nonlocal written
            tokens = accounting.get("encodedTokens")
            value.update(studyArm=arm, independentSamples=0,
                         computeAccounting={"encodedTokens": tokens,
                                            "processedTokens": tokens if value["error"] is None and value["actualBackbonePythonForwards"] == 1 else None})
            with (dest / "raw.jsonl").open("a") as stream:
                stream.write(factor.protocol.canonical(value) + "\n");stream.flush()
            written += 1;accounting.clear()
        result = factor.evaluation.evaluate_rows(rows, runtime.tokenizer, forward, record)
        verify(study)  # Recheck model/data/profile/source identities before reporting.
        result.update(version=VERSION, studyArm=arm, independentSamples=0, qualified=False,
                      backend=runtime.backend, checkpointWeightsSha256=study["checkpointWeightsSha256"],
                      sourceIntegrityAfter=True, resourceMode="shared", exclusiveResourceClaim=False,
                      rawSha256=sha(dest / "raw.jsonl"), scope="correlated first60 public-development probe; inference context shift; shared resources; no host SLA or qualification")
        write(dest / "summary.json", result)
        return result
    finally:
        try:
            if runtime is not None:runtime.close()
        finally:
            write(dest / "completion.json", {"rowsWritten": written, "summaryWritten": (dest / "summary.json").exists(), "qualified": False})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["prepare", "run", "worker"])
    for key in ["legacy-study", "legacy-sha", "checkpoint", "baseline", "profile-module", "authorization-dataset", "field-dataset", "destination", "study", "budget", "expected-sha"]:
        parser.add_argument("--" + key)
    parser.add_argument("--arm", choices=ARMS)
    args = parser.parse_args()
    if args.phase == "prepare":
        if not all([args.legacy_study,args.legacy_sha,args.checkpoint,args.baseline,args.profile_module,args.authorization_dataset,args.field_dataset,args.destination]):
            parser.error("Complete original/profile/baseline bindings and new destination required")
        prepare(args.legacy_study,args.legacy_sha,args.checkpoint,args.baseline,args.profile_module,dict(zip(PROFILES,[args.authorization_dataset,args.field_dataset])),args.destination)
        print(json.dumps({"prepared": True, "qualified": False, "resourceAuthority": False}));return
    if not all([args.study,args.budget,args.arm]):parser.error("Sealed study, shared operator budget and declared arm required")
    study_path = Path(args.study).resolve()
    if args.phase == "worker" and (not args.expected_sha or sha(study_path) != args.expected_sha):parser.error("Immutable worker study binding required")
    study, window = read(study_path), read(args.budget)
    factor, _ = verify(study, window)
    dest = study_path.parent / args.arm
    if args.phase == "worker":result = diagnostic(study,window,args.arm,dest)
    else:
        execution = study_path.parent / (args.arm + "-execution.json")
        if execution.exists() or dest.exists():parser.error("New immutable execution required")
        write(execution,{"status":"running","qualified":False,"studySha256":sha(study_path),"budgetId":window["id"],"resourceMode":"shared"})
        command=[sys.executable,str(Path(__file__).resolve()),"worker","--study",str(study_path),"--budget",str(Path(args.budget).resolve()),"--arm",args.arm,"--expected-sha",sha(study_path)]
        resource_file=study_path.parent/(args.arm+"-resources.jsonl")
        try:
            with resource_file.open("x") as stream:
                resource_file.chmod(0o600)
                def observe(event):stream.write(json.dumps(event)+"\n");stream.flush()
                result=resource_guard().run_guarded(command,window,study["sources"],factor.verify_sources,factor.stop_owned,factor.inventory,observe=observe)
        except KeyboardInterrupt:
            result={"status":"stopped","reason":"operator-interrupted","qualified":False,"resourceMode":"shared"}
        except Exception as error:
            result={"status":"failed","reason":"admission-failure:"+type(error).__name__,"qualified":False,"resourceMode":"shared"}
        write(execution,result)
    print(json.dumps(result))
    if result.get("status") in ["stopped","failed"]:raise SystemExit(1)


if __name__ == "__main__": main()
