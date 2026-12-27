"""Public factor-scoring protocol; importing it never imports a model or MLX.

Each semantic field is scored in the SAME backbone pass. Choice order is not a
confidence estimate. The host assembles fields; no spell IDs or gold labels are
sent to the model. Semantic coverage must be evaluated independently.
"""
import hashlib
import json
import math

VERSION = "semantic-factors.v1"
MAX_TOKENS = 4096
MAX_CHOICES = 256


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def validate(packet):
    if not isinstance(packet, dict) or set(packet) != {"version", "requestId", "context", "groups", "maxTokens", "budgetMs"} or packet["version"] != VERSION:
        raise ValueError("Versioned complete semantic packet required")
    if not isinstance(packet["requestId"], str) or not packet["requestId"] or not isinstance(packet["context"], str) or not 0 < len(packet["context"]) <= 65536:
        raise ValueError("Original request and bounded context required")
    if type(packet["maxTokens"]) is not int or not 1 <= packet["maxTokens"] <= MAX_TOKENS or type(packet["budgetMs"]) not in (int, float) or not math.isfinite(packet["budgetMs"]) or not 0 < packet["budgetMs"] <= 250:
        raise ValueError("Unchanged deadline and complete input cap required")
    groups = packet["groups"]
    if not isinstance(groups, list) or not groups or len(groups) > 64:
        raise ValueError("Bounded semantic field groups required")
    ids, choices = set(), 0
    for group in groups:
        if not isinstance(group, dict) or set(group) != {"id", "choices"} or not isinstance(group["id"], str) or not group["id"] or group["id"] in ids:
            raise ValueError("Unique semantic field identities required")
        ids.add(group["id"])
        if not isinstance(group["choices"], list) or len(group["choices"]) < 2 or any(not isinstance(c, str) or not c or len(c) > 1024 for c in group["choices"]) or len(set(group["choices"])) != len(group["choices"]):
            raise ValueError("Complete distinct field choices required")
        choices += len(group["choices"])
    if choices > MAX_CHOICES:
        raise ValueError("Semantic field budget exceeded; do not truncate")
    return groups


def pack(packet, tokenizer):
    groups = validate(packet)
    def encode(text):
        tokens = list(tokenizer.encode(text, add_special_tokens=False))
        if not tokens or any(type(t) is not int or t < 0 for t in tokens):
            raise ValueError("Invalid complete segment encoding")
        return tokens
    tokens = encode(packet["context"])
    context_tokens = len(tokens)
    positions, ranges = [], []
    for group in groups:
        begin = len(positions)
        for choice in group["choices"]:
            tokens.extend(encode(f"\nField {group['id']}: {choice}. Correct?"))
            positions.append(len(tokens) - 1)
        ranges.append([begin, len(positions)])
    if len(tokens) > packet["maxTokens"]:
        raise ValueError("Complete context would truncate")
    return {"tokens": tokens, "positions": positions, "ranges": ranges,
            "contextTokens": context_tokens, "packetDigest": digest(packet)}


def select(packet, scores):
    groups = validate(packet)
    if not isinstance(scores, list) or len(scores) != sum(len(g["choices"]) for g in groups) or any(type(s) not in (int, float) or not math.isfinite(s) for s in scores):
        raise ValueError("Finite score for every semantic choice required")
    offset, selected = 0, {}
    for group in groups:
        segment = scores[offset:offset + len(group["choices"])]
        maximum = max(segment)
        if segment.count(maximum) != 1:
            raise ValueError("Tied field scores are unresolved, not a first-choice default")
        selected[group["id"]] = group["choices"][segment.index(maximum)]
        offset += len(segment)
    return selected


def score(packet, tokenizer, forward, clock):
    started = clock()
    packed = pack(packet, tokenizer)
    elapsed = lambda: (clock() - started) * 1000
    if elapsed() >= packet["budgetMs"]:
        return {"timedOut": True, "backbonePasses": 0, "elapsedMs": elapsed()}
    values = list(forward(packed))  # One invocation, all semantic groups.
    selection = select(packet, values)
    duration = elapsed()
    return {"version": VERSION, "packetDigest": packed["packetDigest"],
            "scores": values, "selected": selection, "timedOut": duration >= packet["budgetMs"],
            "backbonePasses": 1, "generatedTokens": 0, "inputTokens": len(packed["tokens"]),
            "contextTokens": packed["contextTokens"], "elapsedMs": duration}
