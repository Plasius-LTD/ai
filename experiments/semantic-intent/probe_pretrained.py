"""Opt-in public development probe. Not a held-out evaluation or a fitted model.

Uses the local pretrained Qwen tied embedding's Yes/No directions to score
semantic field candidates. Exactly one backbone invocation per request, no text
generation, retries, warmup calls, cached scores or private-bank access. This
zero-shot baseline may fail; all raw predictions and deadline misses are kept.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.request
from domain import packet, assemble
from protocol import pack, select

PUBLIC_CASES = [
    ("create", "Create heat at Mira as a ball, strength 3, near reach, brief duration."),
    ("remove", "Remove heat from Mira as a ball, strength 3, near reach, brief duration."),
    ("inbound", "Transfer heat from Mira into me as a ball, strength 3, near reach, brief duration."),
    ("outbound", "Transfer heat from me into Mira as a ball, strength 3, near reach, brief duration."),
]
EXPECTED = dict(mode="act", resource="heat", shape="ball", strength="3", reach="near", duration="brief", target="Mira", forbidden="none", condition="none", unresolved="none")


def resources():
    with urllib.request.urlopen("http://127.0.0.1:11434/api/ps", timeout=3) as response:
        models = json.load(response).get("models")
    if models != []: raise RuntimeError("Competing Ollama model loaded; no GPU admission")
    processes = subprocess.check_output(["ps", "-axo", "pid,comm"], text=True)
    competitors = []
    for row in processes.splitlines()[1:]:
        parts = row.strip().split(None, 1)
        if len(parts) != 2: continue
        pid, name = int(parts[0]), Path(parts[1]).name.lower()
        if pid != os.getpid() and (name.startswith("python") or name == "ollama_llama_server"):
            competitors.append({"pid": pid, "name": name})
    if competitors: raise RuntimeError(f"Competing potential model process: {competitors}")
    return {"ollamaModels": [], "competingModelProcesses": competitors, "checkedAt": time.time()}


def main():
    parser = argparse.ArgumentParser();parser.add_argument("--model", required=True);parser.add_argument("--output", required=True);args = parser.parse_args()
    dest = Path(args.output)
    if dest.exists(): raise RuntimeError("Never overwrite a prior probe")
    dest.mkdir(parents=True)
    source = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(__file__).parent.glob("*.py")}
    base = Path(args.model)
    model_files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in base.iterdir() if p.is_file()}
    admission = {"source": source, "model": model_files, "resources": resources(), "purpose": "public-zero-shot-development-only", "privateInputsRead": 0, "modelCallsPlanned": len(PUBLIC_CASES), "threshold": .9, "deadlineMs": 250}
    (dest / "admission.json").write_text(json.dumps(admission, indent=2))
    # This is the first GPU/model acquisition. No tokenizer-only hidden warmup.
    import mlx.core as mx
    from mlx_lm import load
    load_started = time.perf_counter();model, tokenizer = load(str(base));model.eval();mx.eval(model.parameters())
    load_ms = (time.perf_counter() - load_started) * 1000
    if not model.args.tie_word_embeddings: raise RuntimeError("Pinned tied embedding architecture required")
    ids = [tokenizer.encode(word, add_special_tokens=False) for word in ["Yes", "No"]]
    if any(len(row) != 1 for row in ids): raise RuntimeError("Pinned single-token answer directions required")
    directions = model.model.embed_tokens(mx.array([ids[0][0], ids[1][0]])).astype(mx.float32);mx.eval(directions)
    outcomes = []
    try:
        for index, (flow, text) in enumerate(PUBLIC_CASES):
            check = resources();started = time.perf_counter()
            p = packet(f"public-dev-{index}", text, {"facts": {}, "targets": [{"id": "mira", "name": "Mira", "position": [1, 0, 0], "facts": {"affiliation": "enemy"}}]})
            p["context"] = "For each following field candidate, answer Yes if it matches the ORIGINAL request or No otherwise. No stated prohibition or condition means none. Interpret meaning, not just shared words.\n" + p["context"]
            packed = pack(p, tokenizer)
            backbone_passes = 0
            backbone_passes += 1
            hidden = model.model(mx.array([packed["tokens"]]))  # Sole backbone call.
            query_hidden = hidden[0, mx.array(packed["positions"])].astype(mx.float32)
            logits = query_hidden @ directions.T
            values = (logits[:, 0] - logits[:, 1]).tolist()
            selected = select(p, values);raw_intent = assemble(selected)
            elapsed = (time.perf_counter() - started) * 1000
            expected = {**EXPECTED, "flow": flow}
            row = {"id": p["requestId"], "text": text, "packet": p, "scores": values, "selected": selected, "rawIntent": raw_intent, "expected": expected,
                   "exact": selected == expected, "elapsedMs": elapsed, "timedOut": elapsed >= 250, "backbonePasses": backbone_passes,
                   "inputTokens": len(packed["tokens"]), "contextTokens": packed["contextTokens"], "generatedTokens": 0, "resources": check,
                   "confidence": None, "binding": None, "qualified": False}
            outcomes.append(row)
            with (dest / "raw.jsonl").open("a") as stream: stream.write(json.dumps(row) + "\n")
            print(json.dumps({k: row[k] for k in ["id", "selected", "exact", "elapsedMs", "inputTokens", "timedOut"]}), flush=True)
            mx.clear_cache()
    finally:
        (dest / "summary.json").write_text(json.dumps({"purpose": "public-development-baseline", "cases": len(outcomes), "exact": sum(r["exact"] for r in outcomes), "timeouts": sum(r["timedOut"] for r in outcomes), "loadMs": load_ms, "fitCreated": False, "privateInputsRead": 0, "qualified": False}, indent=2))
        del model;mx.clear_cache()

if __name__ == "__main__": main()
