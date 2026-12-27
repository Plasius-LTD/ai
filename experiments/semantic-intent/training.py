"""Opt-in public semantic-factor pilot. Importing performs no MLX/model work.

Only the audited QueryScorer factory is reused. Packing, field mapping, grouped
loss, data and checkpoint metadata are new; no old binding protocol is used.
CPU functions accept fake tokenizers/arrays in tests. Resource admission is an
audit precondition, never a replacement for the root agent's explicit approval.
"""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import random
import re
import sys
import time
import domain
import protocol
import dataset

VERSION = "public-semantic-factor-training.v1"
HERE = Path(__file__).resolve().parent
FACTORY = HERE.parents[2] / "lantern-guide/experiments/scorer_v7.py"
SOURCE_FILES = [HERE / name for name in ["domain.py", "protocol.py", "dataset.py", "training.py"]] + [FACTORY]
OPTIMIZER = {"learningRate": 0.0001, "beta1": 0.9, "beta2": 0.999, "epsilon": 1e-8, "weightDecay": 0.01, "clipNorm": 1.0}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sources():
    return {str(p): sha(p) for p in SOURCE_FILES}


def read_rows(path):
    with Path(path).open() as stream:
        return [json.loads(line) for line in stream if line.strip()]


def prepare(records, tokenizer):
    dataset.validate_rows(records)
    prepared, observations = [], {}
    for row in records:
        packet = row["packet"]
        packed = protocol.pack(packet, tokenizer)  # New semantic-factor pack only.
        labels = [start + group["choices"].index(row["goldFields"][group["id"]])
                  for group, (start, _) in zip(packet["groups"], packed["ranges"])]
        query_map = [(g["id"], list(g["choices"])) for g in packet["groups"]]
        key = protocol.digest({"tokens": packed["tokens"], "positions": packed["positions"]})
        if key in observations and observations[key] != (labels, query_map):
            raise ValueError("Conflicting labels for identical encoded observation")
        observations[key] = (labels, query_map)
        prepared.append({"id": row["id"], "family": row["constructionFamily"], "pack": packed,
                         "labels": labels, "queryMap": query_map, "encodingDigest": key,
                         "maxTokens": packet["maxTokens"]})
    return prepared


def verify_split(training, development, encoded_training=None, encoded_development=None):
    a, b = dataset.validate_rows(training), dataset.validate_rows(development)
    if not training or not development or set(a["families"]) & set(b["families"]) or a["observationKeys"] & b["observationKeys"]:
        raise ValueError("Construction or visible observation leaked across partitions")
    if (encoded_training is None) != (encoded_development is None):
        raise ValueError("Both complete encoded partitions required")
    if encoded_training is not None:
        # Token-only overlap also rejects a lossy tokenizer hiding source changes.
        x = {tuple(r["pack"]["tokens"]) for r in encoded_training}
        if any(tuple(r["pack"]["tokens"]) in x for r in encoded_development):
            raise ValueError("Identical complete token sequence leaked across partitions")


def collate(records):
    if not records:
        raise ValueError("Empty semantic batch")
    caps = {r["maxTokens"] for r in records}
    if len(caps) != 1:
        raise ValueError("Mixed token caps")
    cap = next(iter(caps))
    length = min(cap, 32 * math.ceil(max(len(r["pack"]["tokens"]) for r in records) / 32))
    choices = max(len(r["pack"]["positions"]) for r in records)
    tokens, positions, valid, ranges, labels = [], [], [], [], []
    for row in records:
        p, y = row["pack"], row["labels"]
        if not p["tokens"] or len(p["tokens"]) > cap or len(p["positions"]) != sum(len(g[1]) for g in row["queryMap"]):
            raise ValueError("Incomplete token/query map")
        expected = 0
        for (a, b), label, (_, menu) in zip(p["ranges"], y, row["queryMap"]):
            if a != expected or b - a != len(menu) or type(label) is not int or not a <= label < b:
                raise ValueError("Group-local label/range mismatch")
            expected = b
        if len(y) != len(p["ranges"]) or len(y) != len(row["queryMap"]) or expected != len(p["positions"]):
            raise ValueError("Exactly one supervised choice per field required")
        if any(type(t) is not int or t < 0 for t in p["tokens"]) or any(type(p0) is not int or not p["contextTokens"] <= p0 < len(p["tokens"]) for p0 in p["positions"]) or p["positions"][-1] != len(p["tokens"]) - 1 or any(a >= b for a, b in zip(p["positions"], p["positions"][1:])):
            raise ValueError("Complete ordered query positions required")
        n = len(p["positions"])
        tokens.append(p["tokens"] + [0] * (length - len(p["tokens"])))
        positions.append(p["positions"] + [0] * (choices - n))
        valid.append([True] * n + [False] * (choices - n))
        ranges.append(p["ranges"]); labels.append(y)
    return {"tokens": tokens, "positions": positions, "valid": valid, "ranges": ranges, "labels": labels}


def grouped_loss(logits, ranges, labels, logsumexp, mean):
    """No cross-field/global normalizer; every field contributes once per row."""
    terms = []
    if len(logits) != len(ranges) or len(logits) != len(labels):
        raise ValueError("Batch shape mismatch")
    for values, groups, gold in zip(logits, ranges, labels):
        if len(groups) != len(gold):
            raise ValueError("Missing field label")
        for (a, b), index in zip(groups, gold):
            if type(index) is not int or not 0 <= a <= index < b <= len(values):
                raise ValueError("Cross-group label is invalid")
            terms.append(logsumexp(values[a:b]) - values[index])
    if not terms:
        raise ValueError("No field groups")
    return mean(terms)


def python_grouped_loss(logits, ranges, labels):
    def lse(xs):
        if any(not math.isfinite(v) for v in xs): raise ValueError("Nonfinite logits")
        m = max(xs)
        return m + math.log(sum(math.exp(x - m) for x in xs))
    return grouped_loss(logits, ranges, labels, lse, lambda terms: sum(terms) / len(terms))


def forward_grouped(model, batch, array, logsumexp, mean):
    logits = model(array(batch["tokens"]), array(batch["positions"]), array(batch["valid"]))
    # A single architecture call, all field groups. Actual backbone call profiling
    # is separate from this loss and is recorded on admitted execution.
    return grouped_loss(logits, batch["ranges"], batch["labels"], logsumexp, mean)


def adamw_step(parameters, gradients, state, step, cfg, sqrt=math.sqrt, sum_squares=lambda g: g * g):
    """Bias-corrected AdamW with global gradient clipping, independent of MLX."""
    if not parameters or type(step) is not int or step < 1 or set(parameters) != set(gradients) or set(cfg) != set(OPTIMIZER):
        raise ValueError("Explicit optimizer step/config/parameter mapping required")
    if any(not math.isfinite(v) for v in cfg.values()) or not 0 <= cfg["beta1"] < 1 or not 0 <= cfg["beta2"] < 1 or min(cfg["learningRate"], cfg["epsilon"], cfg["clipNorm"]) <= 0 or cfg["weightDecay"] < 0:
        raise ValueError("Invalid optimizer parameters")
    norm = math.sqrt(sum(float(sum_squares(g)) for g in gradients.values()))
    if not math.isfinite(norm): raise ValueError("Nonfinite gradient")
    scale = min(1., cfg["clipNorm"] / max(norm, 1e-30))
    output, moments = {}, {}
    b1, b2, lr = cfg["beta1"], cfg["beta2"], cfg["learningRate"]
    for name, parameter in parameters.items():
        g = gradients[name] * scale
        m, v = state.get(name, (0., 0.))
        m, v = b1 * m + (1 - b1) * g, b2 * v + (1 - b2) * g * g
        estimate = (m / (1 - b1 ** step)) / (sqrt(v / (1 - b2 ** step)) + cfg["epsilon"])
        output[name] = parameter * (1 - lr * cfg["weightDecay"]) - lr * estimate
        moments[name] = (m, v)
    return output, moments, {"gradientNormBeforeClip": norm, "clipScale": scale}


def plan_batches(size, updates, batch_size, seed):
    if any(type(v) is not int or v < 1 for v in [size, updates, batch_size]) or batch_size > size:
        raise ValueError("Positive full batch plan required")
    rng, order, cursor, plan = random.Random(seed), [], 0, []
    for _ in range(updates):
        batch = []
        while len(batch) < batch_size:
            if cursor == len(order):
                order = list(range(size)); rng.shuffle(order); cursor = 0
            take = min(batch_size - len(batch), len(order) - cursor)
            batch.extend(order[cursor:cursor + take]); cursor += take
        plan.append(batch)
    return plan


def metrics(records, observed_scores):
    if len(records) != len(observed_scores): raise ValueError("Every development observation must be retained")
    exact = ir_exact = unresolved = 0
    fields = {key: 0 for key in records[0]["goldFields"]} if records else {}
    for row, values in zip(records, observed_scores):
        try:
            selected = protocol.select(row["packet"], values)
            exact += selected == row["goldFields"]
            ir_exact += domain.assemble(selected) == row["goldIntent"]
            for key in fields: fields[key] += selected[key] == row["goldFields"][key]
        except ValueError:
            unresolved += 1  # Ties/invalid vectors remain complete-decision failures.
    return {"rows": len(records), "exactFields": exact, "exactIR": ir_exact, "perFieldCorrect": fields,
            "unresolved": unresolved, "qualified": False, "confidenceFit": False,
            "scope": "public single-composite-effect development only"}


def proposed_config(data_root, base):
    root = Path(data_root).resolve()
    return {"version": VERSION, "variant": "lora4-r8-mlp", "base": str(Path(base).resolve()),
            "dataRoot": str(root), "dataManifestDigest": sha(root / "manifest.json"),
            "dataFiles": {n: sha(root / n) for n in ["training.jsonl", "development.jsonl", "training-inventory.json"]},
            "sourceFiles": sources(), "updates": 200, "batchSize": 4, "seed": 17,
            "optimizer": dict(OPTIMIZER), "maxTokens": 4096, "deadlineMs": 250,
            "loss": "mean grouped cross entropy, one decision for every field", "evaluateDevelopment": False,
            "trainingReady": False, "qualification": "none; no independent data or confidence fit"}


def verify_admission(config, admission):
    required = {"sourceDigest", "dataDigest", "configDigest", "baseFiles", "resourceAdmissionId", "purpose"}
    if not isinstance(admission, dict) or set(admission) != required or admission.get("purpose") != "public-semantic-factor-pilot" or not isinstance(admission.get("resourceAdmissionId"), str) or not 0 < len(admission["resourceAdmissionId"]) <= 128:
        raise RuntimeError("Explicit frozen pilot resource admission required before model/tokenizer imports")
    for key in ["sourceDigest", "dataDigest", "configDigest"]:
        if not isinstance(admission[key], str) or not re.fullmatch("[0-9a-f]{64}", admission[key]): raise RuntimeError("Invalid admission digest")
    if admission["sourceDigest"] != protocol.digest(config["sourceFiles"]) or admission["configDigest"] != protocol.digest(config) or admission["dataDigest"] != protocol.digest(config["dataFiles"]):
        raise RuntimeError("Admission/source/data/config identity mismatch")
    if config["sourceFiles"] != sources() or config["version"] != VERSION or config["variant"] != "lora4-r8-mlp" or config["maxTokens"] != 4096 or config["deadlineMs"] != 250 or config["evaluateDevelopment"] is not False:
        raise RuntimeError("Frozen semantic-factor source or contract mismatch")
    root = Path(config["dataRoot"])
    if sha(root / "manifest.json") != config["dataManifestDigest"] or any(sha(root / n) != d for n, d in config["dataFiles"].items()): raise RuntimeError("Data drift")
    base = Path(config["base"])
    if not isinstance(admission["baseFiles"], dict) or not admission["baseFiles"] or any(Path(n).name != n or sha(base / n) != d for n, d in admission["baseFiles"].items()): raise RuntimeError("Pinned local base files required")
    actual_files = {p.name for p in base.iterdir() if p.is_file()}
    if actual_files != set(admission["baseFiles"]): raise RuntimeError("Incomplete local base identity")
    return {k: admission[k] for k in ["sourceDigest", "dataDigest", "resourceAdmissionId"]}


class BackboneCounter:
    """Observed Python call-profile count, not a manually incremented claim."""
    def __init__(self, backbone_model):
        self.code = type(backbone_model).__call__.__code__; self.count = 0
    def __enter__(self):
        self.previous = sys.getprofile()
        if self.previous is not None: raise RuntimeError("No competing call profiler during measurement")
        sys.setprofile(self.profile); return self
    def profile(self, frame, event, arg):
        if event == "call" and frame.f_code is self.code: self.count += 1
    def __exit__(self, *_): sys.setprofile(self.previous)


def run_training(config, admission, destination):
    factory_admission = verify_admission(config, admission)  # FIRST before GPU imports.
    dest = Path(destination); dest.mkdir(parents=True, exist_ok=False)
    (dest / "admission.json").write_text(json.dumps(admission, indent=2) + "\n")
    (dest / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    spec = importlib.util.spec_from_file_location("audited_architecture_only", FACTORY)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    model, tokenizer = module.build_scorer(config["variant"], factory_admission, config["base"], config["seed"])
    import mlx.core as mx
    import mlx.nn as nn
    from mlx.utils import tree_flatten, tree_unflatten
    root = Path(config["dataRoot"])
    training, development = read_rows(root / "training.jsonl"), read_rows(root / "development.jsonl")
    verify_split(training, development)
    encoded, encoded_dev = prepare(training, tokenizer), prepare(development, tokenizer)
    verify_split(training, development, encoded, encoded_dev)
    token_audit = {"trainingRows": len(encoded), "developmentRows": len(encoded_dev), "maxTrainingTokens": max(len(r["pack"]["tokens"]) for r in encoded), "maxDevelopmentTokens": max(len(r["pack"]["tokens"]) for r in encoded_dev), "truncated": 0, "backbonePasses": 0}
    (dest / "token-audit.json").write_text(json.dumps(token_audit, indent=2) + "\n")
    batches = plan_batches(len(encoded), config["updates"], config["batchSize"], config["seed"])
    (dest / "batch-plan.json").write_text(json.dumps(batches) + "\n")
    state, completed = {}, 0
    model.train()
    initial_parameters = dict(tree_flatten(model.trainable_parameters()))
    def loss(network, batch):
        return forward_grouped(network, batch, mx.array, mx.logsumexp, lambda xs: mx.mean(mx.stack(xs)))
    value_grad = nn.value_and_grad(model, loss)
    try:
        for step, indices in enumerate(batches, 1):
            batch = collate([encoded[i] for i in indices])
            started = time.perf_counter()
            with BackboneCounter(model.backbone.model) as count:
                value, grads = value_grad(model, batch)
                mx.eval(value, grads)
            if count.count != 1: raise RuntimeError("Training batch did not execute exactly one backbone Python forward")
            flat = dict(tree_flatten(model.trainable_parameters())); gradients = dict(tree_flatten(grads))
            updated, state, clipping = adamw_step(flat, gradients, state, step, config["optimizer"], mx.sqrt, lambda x: mx.sum(x.astype(mx.float32) ** 2).item())
            if not math.isfinite(value.item()) or any(not mx.all(mx.isfinite(p)).item() for p in updated.values()): raise RuntimeError("Nonfinite loss/weights")
            model.update(tree_unflatten(list(updated.items()))); mx.eval(model.parameters(), state)
            completed = step
            row = {"update": step, "rowIds": [training[i]["id"] for i in indices], "loss": value.item(), "supervisedFieldDecisions": sum(len(y) for y in batch["labels"]), "actualBackbonePythonForwards": count.count, "elapsedMs": (time.perf_counter() - started) * 1000, **clipping}
            with (dest / "updates.jsonl").open("a") as stream: stream.write(protocol.canonical(row) + "\n"); stream.flush()
        weights = dict(tree_flatten(model.trainable_parameters()))
        mx.save_safetensors(str(dest / "model.safetensors"), weights)
        metadata = {"version": VERSION, "variant": config["variant"], "completedUpdates": completed, "seed": config["seed"], "initialTrainableKeys": sorted(initial_parameters), "sourceDigest": admission["sourceDigest"], "dataDigest": admission["dataDigest"], "configDigest": admission["configDigest"], "baseFiles": admission["baseFiles"], "modelSha256": sha(dest / "model.safetensors"), "tokenAuditDigest": sha(dest / "token-audit.json"), "batchPlanDigest": sha(dest / "batch-plan.json"), "optimizer": config["optimizer"], "groupedFields": [g["id"] for g in domain.groups()], "developmentEvaluated": False, "qualified": False}
        (dest / "checkpoint-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
        verify_admission(config, admission)
        return metadata
    finally:
        (dest / "completion.json").write_text(json.dumps({"completedUpdates": completed, "plannedUpdates": config["updates"], "checkpointWritten": (dest / "checkpoint-metadata.json").exists(), "developmentEvaluated": False, "qualified": False}, indent=2) + "\n")
        del model; mx.clear_cache()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(); parser.add_argument("--config", required=True); parser.add_argument("--admission", required=True); parser.add_argument("--destination", required=True)
    args = parser.parse_args()
    print(json.dumps(run_training(json.loads(Path(args.config).read_text()), json.loads(Path(args.admission).read_text()), args.destination)))
