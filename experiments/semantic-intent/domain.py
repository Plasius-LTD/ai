"""Public development ontology for the first factor-scoring experiment.

This is an experiment domain, not the actor core's ontology. Real game laws,
effect vocabularies and target policies are supplied by the host.
"""
import json
from protocol import VERSION

RESOURCES = ["heat", "cold", "lightning", "water", "light", "shadow", "force", "sound", "life", "mist"]
FLOW = {
    "create": {"operation": "create", "source": "void", "destination": "target"},
    "remove": {"operation": "remove", "source": "target", "destination": "void"},
    "inbound": {"operation": "transfer", "source": "target", "destination": "actor"},
    "outbound": {"operation": "transfer", "source": "actor", "destination": "target"},
}
SHAPES = ["point", "ball", "cone", "line", "field"]
STRENGTHS = [str(i) for i in range(1, 11)]
REACH = ["contact", "near", "far"]
DURATION = ["instant", "brief", "sustained", "long", "permanent"]
TARGETS = {
    "Mira": {"kind": "name", "value": "Mira"},
    "Soren": {"kind": "name", "value": "Soren"},
    "nearest-enemy": {"kind": "nearest", "where": {"affiliation": "enemy"}},
    "nearest-ally": {"kind": "nearest", "where": {"affiliation": "ally"}},
    "selected": {"kind": "reference", "value": "selected"},
    "leftmost-enemy": {"kind": "axis", "axis": 0, "direction": "min", "where": {"affiliation": "enemy"}},
    "rightmost-enemy": {"kind": "axis", "axis": 0, "direction": "max", "where": {"affiliation": "enemy"}},
}
CONDITIONS = {
    "none": None,
    "raining": {"key": "weather.raining", "equals": True},
    "dry": {"key": "weather.raining", "equals": False},
    "burning": {"key": "target.burning", "equals": True},
    "not-burning": {"key": "target.burning", "equals": False},
}


def groups(resources=RESOURCES):
    return [{"id": key, "choices": list(values)} for key, values in [
        ("mode", ["act", "wait", "clarify"]), ("flow", FLOW),
        ("resource", resources), ("shape", SHAPES), ("strength", STRENGTHS),
        ("reach", REACH), ("duration", DURATION), ("target", TARGETS),
        ("forbidden", ["none", *resources]), ("condition", CONDITIONS),
        ("unresolved", ["none", "unknown"]),
    ]]


def packet(request_id, text, context, resources=RESOURCES, definitions=()):
    # No action identity, expected label, gold intent or shortlist is included.
    vocabulary = {"flow": FLOW, "resources": list(resources), "concepts": list(definitions),
                  "shape": SHAPES, "strength": "integer from 1 through 10", "reach": REACH,
                  "duration": DURATION, "targetPolicies": TARGETS, "conditions": CONDITIONS}
    prefix = "Interpret the original request. Choose each semantic field. Preserve direction, conditions and prohibitions. Unknown details remain unknown.\n"
    body = {"vocabulary": vocabulary, "characterContext": context, "originalRequest": text}
    return {"version": VERSION, "requestId": request_id, "context": prefix + json.dumps(body, ensure_ascii=False, separators=(",", ":")),
            "groups": groups(resources), "maxTokens": 4096, "budgetMs": 250}


def assemble(selected):
    mode = selected["mode"]
    base = {"schema": "semantic-intent.v1", "mode": mode, "desired": [], "forbidden": [], "conditions": [], "target": None,
            "unresolved": [] if selected["unresolved"] == "none" else ["unresolved-input"]}
    if mode != "act":
        return base
    effect = {**FLOW[selected["flow"]], "resource": selected["resource"], "shape": selected["shape"],
              "strength": int(selected["strength"]), "reach": selected["reach"], "duration": selected["duration"]}
    base["desired"] = [effect]
    base["target"] = TARGETS[selected["target"]]
    if selected["forbidden"] != "none": base["forbidden"] = [{"resource": selected["forbidden"]}]
    if selected["condition"] != "none": base["conditions"] = [CONDITIONS[selected["condition"]]]
    return base
