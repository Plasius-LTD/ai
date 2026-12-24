"""Separately admitted PUBLIC development evaluation of new factor checkpoints.

No private data, confidence fit, action dispatch or complete host SLA is claimed.
Loading is setup; each request is retokenized and timed independently, with all
raw scores/errors retained. Importing this module never imports MLX or a model.
"""
import argparse
import importlib.util
import json
import math
from pathlib import Path
import time
import domain
import protocol
import training

VERSION = "public-semantic-factor-development.v1"


def sources():
    return {**training.sources(), str(Path(__file__).resolve()): training.sha(__file__)}


def verify(config, admission, checkpoint):
    required = {"purpose", "resourceAdmissionId", "sourceFiles", "sourceDigest", "configDigest", "dataDigest", "baseFiles", "checkpointMetadataSha256", "checkpointWeightsSha256"}
    if not isinstance(admission, dict) or set(admission) != required or admission["purpose"] != "public-semantic-factor-development" or not isinstance(admission["resourceAdmissionId"], str) or not 0 < len(admission["resourceAdmissionId"]) <= 128:
        raise RuntimeError("Separate explicit development resource admission required")
    if admission["sourceFiles"] != sources() or admission["sourceDigest"] != protocol.digest(sources()) or admission["configDigest"] != protocol.digest(config) or admission["dataDigest"] != protocol.digest(config["dataFiles"]):
        raise RuntimeError("Evaluation source/data/config mismatch")
    # Validation only: resource acquisition below still uses this separate grant.
    linked_pilot = {"sourceDigest": protocol.digest(config["sourceFiles"]), "dataDigest": admission["dataDigest"], "configDigest": admission["configDigest"], "baseFiles": admission["baseFiles"], "resourceAdmissionId": admission["resourceAdmissionId"], "purpose": "public-semantic-factor-pilot"}
    training.verify_admission(config, linked_pilot)
    root = Path(checkpoint)
    if training.sha(root / "checkpoint-metadata.json") != admission["checkpointMetadataSha256"] or training.sha(root / "model.safetensors") != admission["checkpointWeightsSha256"]:
        raise RuntimeError("New factor checkpoint identity mismatch")
    meta = json.loads((root / "checkpoint-metadata.json").read_text())
    expected = {"version": training.VERSION, "variant": config["variant"], "completedUpdates": config["updates"], "seed": config["seed"], "sourceDigest": linked_pilot["sourceDigest"], "dataDigest": admission["dataDigest"], "configDigest": admission["configDigest"], "baseFiles": admission["baseFiles"], "modelSha256": admission["checkpointWeightsSha256"], "optimizer": config["optimizer"], "groupedFields": [g["id"] for g in domain.groups()], "developmentEvaluated": False, "qualified": False}
    if any(meta.get(k) != v for k, v in expected.items()) or not isinstance(meta.get("initialTrainableKeys"), list) or not meta["initialTrainableKeys"] or len(set(meta["initialTrainableKeys"])) != len(meta["initialTrainableKeys"]):
        raise RuntimeError("Incompatible semantic-factor checkpoint metadata")
    if json.loads((root / "config.json").read_text()) != config:
        raise RuntimeError("Checkpoint training config mismatch")
    original_admission = json.loads((root / "admission.json").read_text())
    training.verify_admission(config, original_admission)
    if original_admission["baseFiles"] != admission["baseFiles"]:
        raise RuntimeError("Checkpoint base differs from development base")
    completion = json.loads((root / "completion.json").read_text())
    if completion.get("completedUpdates") != config["updates"] or completion.get("plannedUpdates") != config["updates"] or completion.get("checkpointWritten") is not True:
        raise RuntimeError("Incomplete training checkpoint")
    data_manifest = json.loads((Path(config["dataRoot"]) / "manifest.json").read_text())
    for name, digest_key in [("token-audit.json", "tokenAuditDigest"), ("batch-plan.json", "batchPlanDigest")]:
        if training.sha(root / name) != meta.get(digest_key): raise RuntimeError("Checkpoint preparation audit mismatch")
    audit = json.loads((root / "token-audit.json").read_text())
    if audit.get("trainingRows") != data_manifest["partitions"]["training"]["rows"] or audit.get("developmentRows") != data_manifest["partitions"]["development"]["rows"] or audit.get("truncated") != 0 or audit.get("backbonePasses") != 0 or any(type(audit.get(k)) is not int or not 1 <= audit[k] <= config["maxTokens"] for k in ["maxTrainingTokens", "maxDevelopmentTokens"]):
        raise RuntimeError("Complete token audit required")
    plan = json.loads((root / "batch-plan.json").read_text())
    if plan != training.plan_batches(audit["trainingRows"], config["updates"], config["batchSize"], config["seed"]):
        raise RuntimeError("Training schedule mismatch")
    return meta


def validate_weights(expected, loaded, recorded_keys, is_finite):
    if not isinstance(loaded, dict) or set(expected) != set(loaded) or sorted(recorded_keys) != sorted(expected):
        raise RuntimeError("Exact trained parameter keys required; no old binding checkpoint")
    for name, value in loaded.items():
        if tuple(value.shape) != tuple(expected[name].shape) or value.dtype != expected[name].dtype or not is_finite(value):
            raise RuntimeError("Trained parameter shape/dtype/finiteness mismatch")


def percentile(values, fraction):
    if not values: return None
    ordered = sorted(values); return ordered[max(0, math.ceil(len(ordered) * fraction) - 1)]


class CountingTokenizer:
    def __init__(self, tokenizer):
        self.tokenizer = tokenizer; self.counts = []
    def encode(self, text, add_special_tokens=False):
        values = list(self.tokenizer.encode(text, add_special_tokens=add_special_tokens))
        self.counts.append(len(values)); return values


class ForwardFailure(RuntimeError):
    def __init__(self, message, passes):
        super().__init__(message); self.actualBackbonePythonForwards = passes


def evaluate_rows(records, tokenizer, forward, write, clock=time.perf_counter):
    latencies, scores, raw_correct, ir_correct = [], [], 0, 0
    late = errors = passes = unknown_passes = 0
    for index, row in enumerate(records):
        wrapped = CountingTokenizer(tokenizer)
        capture = {"scores": None, "actualBackbonePythonForwards": 0}
        selected = intent = result = None; error = None
        started = clock()
        def observed_forward(packed):
            capture["actualBackbonePythonForwards"] = None
            try:
                outcome = forward(packed)
            except Exception as failure:
                if hasattr(failure, "actualBackbonePythonForwards"):
                    capture["actualBackbonePythonForwards"] = failure.actualBackbonePythonForwards
                raise
            capture.update(outcome)
            if outcome["actualBackbonePythonForwards"] != 1:
                raise RuntimeError("Actual backbone call profile must be exactly one")
            return outcome["scores"]
        try:
            result = protocol.score(row["packet"], wrapped, observed_forward, clock)
            selected = result.get("selected")
            if selected is not None: intent = domain.assemble(selected)
        except Exception as exception:
            error = f"{type(exception).__name__}: {exception}"
        duration = (clock() - started) * 1000  # Includes packing, scoring, selection + IR assembly.
        on_time = duration < row["packet"]["budgetMs"] and not (result or {}).get("timedOut", False)
        exact, exact_ir = selected == row["goldFields"], intent == row["goldIntent"]
        raw_correct += exact; ir_correct += exact_ir; late += not on_time; errors += error is not None
        passes += capture["actualBackbonePythonForwards"] or 0
        unknown_passes += capture["actualBackbonePythonForwards"] is None
        latencies.append(duration); scores.append(capture["scores"] if selected is not None else None)
        write({"id": row["id"], "family": row["constructionFamily"], "packet": row["packet"],
               "goldFields": row["goldFields"], "goldIntent": row["goldIntent"], "scores": capture["scores"],
               "selected": selected, "rawIntent": intent, "exactFields": exact, "exactIR": exact_ir,
               "error": error, "elapsedMs": duration, "protocolElapsedMs": (result or {}).get("elapsedMs"),
               "onTime": on_time, "timedOut": not on_time, "inputTokens": sum(wrapped.counts),
               "contextTokens": wrapped.counts[0] if wrapped.counts else 0,
               "actualBackbonePythonForwards": capture["actualBackbonePythonForwards"],
               "generatedTokens": 0, "confidence": None, "binding": None, "qualified": False})
    summary = training.metrics(records, scores)
    # A failed forward/count guard cannot become correct via later metric decoding.
    summary.update(exactFields=raw_correct, exactIR=ir_correct, errorRows=errors, lateRows=late,
                   actualBackbonePythonForwards=passes, unknownBackboneCountRows=unknown_passes, p50Ms=percentile(latencies, .5), p95Ms=percentile(latencies, .95),
                   maxMs=max(latencies) if latencies else None, firstColdMs=latencies[0] if latencies else None,
                   allExactAndOnTime=raw_correct == len(records) and not errors and not late,
                   latencyScope="public semantic interpretation only: complete tokenization, field scoring/selection and IR assembly; no catalogue/target/action host SLA",
                   noWarmup=True, noRetries=True, noScoreCache=True, independentCalibration=False)
    return summary


def run(config, admission, checkpoint, destination):
    meta = verify(config, admission, checkpoint)  # BEFORE any model/MLX import.
    dest = Path(destination); dest.mkdir(parents=True, exist_ok=False)
    (dest / "admission.json").write_text(json.dumps(admission, indent=2) + "\n")
    (dest / "training-config.json").write_text(json.dumps(config, indent=2) + "\n")
    root = Path(config["dataRoot"])
    rows = training.read_rows(root / "development.jsonl")
    training.verify_split(training.read_rows(root / "training.jsonl"), rows)
    expected_count = json.loads((root / "manifest.json").read_text())["partitions"]["development"]["rows"]
    if len(rows) != expected_count: raise RuntimeError("Full development population required")
    spec = importlib.util.spec_from_file_location("audited_factor_architecture_only", training.FACTORY)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    factory_admission = {"sourceDigest": admission["sourceDigest"], "dataDigest": admission["dataDigest"], "resourceAdmissionId": admission["resourceAdmissionId"]}
    load_started = time.perf_counter()
    model, tokenizer = module.build_scorer(config["variant"], factory_admission, config["base"], config["seed"])
    import mlx.core as mx
    from mlx.utils import tree_flatten
    summary = None
    try:
        expected = dict(tree_flatten(model.trainable_parameters()))
        loaded = mx.load(str(Path(checkpoint) / "model.safetensors"))
        validate_weights(expected, loaded, meta["initialTrainableKeys"], lambda p: bool(mx.all(mx.isfinite(p)).item()))
        model.load_weights(list(loaded.items()), strict=False)  # Partial only versus frozen base; trained keys/shapes above exact.
        model.eval(); mx.eval(model.parameters())
        load_ms = (time.perf_counter() - load_started) * 1000
        def forward(packed):
            count = None
            try:
                with training.BackboneCounter(model.backbone.model) as count:
                    values = model(mx.array([packed["tokens"]]), mx.array([packed["positions"]]), mx.array([[True] * len(packed["positions"])]))
                    mx.eval(values)
                return {"scores": values[0, :len(packed["positions"])].tolist(), "actualBackbonePythonForwards": count.count}
            except Exception as failure:
                raise ForwardFailure(f"{type(failure).__name__}: {failure}", count.count if count else None) from failure
        with (dest / "raw.jsonl").open("x") as stream:
            def write(row):
                stream.write(protocol.canonical(row) + "\n"); stream.flush()
            summary = evaluate_rows(rows, tokenizer, forward, write)
        verify(config, admission, checkpoint)
        summary.update(version=VERSION, completeDevelopment=summary["rows"] == expected_count,
                       expectedDevelopmentRows=expected_count, loadMs=load_ms, sourceIntegrityAfter=True,
                       checkpointMetadataSha256=admission["checkpointMetadataSha256"], checkpointWeightsSha256=admission["checkpointWeightsSha256"],
                       sourceDigest=admission["sourceDigest"], dataDigest=admission["dataDigest"], configDigest=admission["configDigest"],
                       rawSha256=training.sha(dest / "raw.jsonl"), qualified=False)
        (dest / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        return summary
    finally:
        (dest / "completion.json").write_text(json.dumps({"summaryWritten": (dest / "summary.json").exists(), "qualified": False, "actualDevelopmentOnly": True}, indent=2) + "\n")
        del model; mx.clear_cache()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(); parser.add_argument("--config", required=True); parser.add_argument("--admission", required=True); parser.add_argument("--checkpoint", required=True); parser.add_argument("--destination", required=True)
    args = parser.parse_args()
    print(json.dumps(run(json.loads(Path(args.config).read_text()), json.loads(Path(args.admission).read_text()), args.checkpoint, args.destination)))
