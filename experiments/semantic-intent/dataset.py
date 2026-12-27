"""Public authored training/development ONLY. No tokenizer, model or private data."""
import argparse
import itertools
import hashlib
import json
import random
from pathlib import Path
import domain
import protocol

VERSION = "public-semantic-factor-data.v1"
TRAIN_FAMILIES = {
 "direct-imperative": "{verb} {resource} from {source} to {destination}; shape {shape}, strength {strength}, reach {reach}, duration {duration}; target {target}.{forbid}{condition}",
 "effect-specification": "My requested effect is {flow}. Resource: {resource}. Shape: {shape}. Strength: {strength}. Reach: {reach}. Duration: {duration}. Apply to {target}.{forbid}{condition}",
 "recipient-fronted": "For {target}, {verb} {resource} from {source} to {destination} using a {shape}, strength {strength}, {reach} reach and {duration} duration.{forbid}{condition}",
 "parameter-record": "Execute this effect: flow {flow}; resource {resource}; shape {shape}; strength {strength}; reach {reach}; duration {duration}; recipient {target}.{forbid}{condition}",
 "explicit-prohibition": "{verb} {resource} from {source} to {destination} as a {shape} with strength {strength}, reach {reach}, duration {duration}, on {target}.{forbid}{condition}",
 "wait-instruction": "Wait. I authorise no action.",
 "information-only": "Explain what an effect is; this is a question for information, not permission to act.",
 "missing-instruction": "I want something done, but I have not specified any effect. Ask me what I mean.",
}
DEV_FAMILIES = {
 "passive-necessity": "{resource} must be moved with flow {flow}, shape {shape}, strength {strength}, reach {reach}, duration {duration}. The intended recipient is {target}.{forbid}{condition}",
 "selected-effect-anaphora": "I select an effect with flow {flow}, resource {resource}, shape {shape}, strength {strength}, reach {reach}, duration {duration}. Carry out that effect on {target}.{forbid}{condition}",
 "directive-complement": "What I order you to do is {verb} {resource} from {source} to {destination}, shape {shape}, strength {strength}, reach {reach}, duration {duration}, targeting {target}.{forbid}{condition}",
 "historical-report": "An effect was used previously. I am reporting history and giving no current instruction.",
 "withdraw-authorisation": "Cancel my request; do not perform an action now.",
 "unspecified-recipient-effect": "I cannot name the effect or its recipient yet; please seek clarification.",
}
NONACT = {"wait-instruction": ("wait", "none"), "information-only": ("wait", "none"), "missing-instruction": ("clarify", "unknown"), "historical-report": ("wait", "none"), "withdraw-authorisation": ("wait", "none"), "unspecified-recipient-effect": ("clarify", "unknown")}
VERBS = {"create": "Create", "remove": "Remove", "inbound": "Draw", "outbound": "Send"}
TARGET_WORDS = {"Mira": "Mira", "Soren": "Soren", "nearest-enemy": "the nearest enemy", "nearest-ally": "the nearest ally", "selected": "the selected recipient", "leftmost-enemy": "the leftmost enemy", "rightmost-enemy": "the rightmost enemy"}
CONDITION_WORDS = {"none": "", "raining": " Only if it is raining.", "dry": " Only if it is not raining.", "burning": " Only if the target is burning.", "not-burning": " Only if the target is not burning."}
STEMS = ["amber", "violet", "silver", "copper", "azure", "ochre"]
SUFFIXES = ["thread", "residue", "charge", "mist", "grain", "resonance"]
CUSTOM_RESOURCES = [f"{a}-{b}" for a, b in itertools.product(STEMS, SUFFIXES)]
DEFAULTS = {"mode": "wait", "flow": "create", "resource": "heat", "shape": "point", "strength": "1", "reach": "contact", "duration": "instant", "target": "Mira", "forbidden": "none", "condition": "none", "unresolved": "none"}
CHARACTER = {"knowledgeRevision": "public-factor-knowledge.v1", "worldRulesRevision": "public-factor-rules.v1", "origin": [0, 0, 0], "targets": [{"id": "mira", "name": "Mira", "position": [-2, 0, 1], "facts": {"affiliation": "enemy"}}, {"id": "soren", "name": "Soren", "position": [1, 0, 2], "facts": {"affiliation": "ally"}}], "references": {"selected": "mira"}, "facts": {}}

def resource_definitions(names):
 return [{"id": name, "definition": f"A character-known resource called {name}; in this public experiment it carries {domain.RESOURCES[CUSTOM_RESOURCES.index(name) % len(domain.RESOURCES)]} resource properties."} for name in names]

def inventory():
 return {"version": VERSION, "scope": "Public supervised construction development, not independent calibration/heldout or open-world semantic qualification", "templates": {"training": TRAIN_FAMILIES, "development": DEV_FAMILIES}, "familyDefinition": "Complete authored request constructions; semantic primitives and component operators deliberately overlap across partitions", "roles": sorted(set(v for d in domain.FLOW.values() for v in [d["source"], d["destination"]])), "flowDefinitions": domain.FLOW, "baseResources": domain.RESOURCES, "dynamicResourceNames": CUSTOM_RESOURCES, "dynamicResourceDefinitions": resource_definitions(CUSTOM_RESOURCES), "topology": {"active": "one directed composite effect, one target policy, zero or one resource prohibition, zero or one world predicate", "inactive": "wait/clarify has no effect/target; unused fields use the predeclared canonical defaults, not output remapping", "unsupported": "unrepresented multi-effect, unknown vocabulary and richer laws are outside this dataset and remain unqualified"}, "activeFieldRules": {"mode": "act for explicitly authorised complete effect; nonActFamilyModes otherwise", "unresolved": "none for complete action and wait; unknown for clarification", "forbidden": "none when absent; never same identity as desired resource in this public population", "condition": "none when absent; preserve stated predicate without assuming it holds", "unusedFields": "all eleven decisions are supervised and evaluated literally; no defaults applied to model outputs"}, "dynamicDefinition": "A character-known resource called NAME; in this public experiment it carries BASE resource properties.", "targetWords": TARGET_WORDS, "conditionWords": CONDITION_WORDS, "forbiddenClause": " Do not affect FORBIDDEN.", "verbs": VERBS, "shapes": domain.SHAPES, "strengths": domain.STRENGTHS, "reach": domain.REACH, "duration": domain.DURATION, "nonActCanonicalUnusedFields": DEFAULTS, "nonActFamilyModes": NONACT, "characterContext": CHARACTER, "exposure": "Every template/context/vocabulary listed here is public development exposure. No dynamic name or effect-vocabulary novelty claim. Action definitions/IDs and catalogue shortlists never enter packets.", "privateDataRead": False, "modelCalls": 0}

def rows(partition, count, seed=17):
 templates = TRAIN_FAMILIES if partition == "training" else DEV_FAMILIES if partition == "development" else None
 if templates is None or type(count) is not int or count < len(templates): raise ValueError("Nonempty declared family population required")
 rng = random.Random(seed + (0 if partition == "training" else 1000003)); result = []
 for i in range(count):
  family = list(templates)[i % len(templates)]
  dynamic = rng.sample(CUSTOM_RESOURCES, 2); resources = list(domain.RESOURCES) + dynamic; rng.shuffle(resources)
  chosen = {g["id"]: rng.choice(g["choices"]) for g in domain.groups(resources)}
  chosen.update(mode="act", unresolved="none")
  if family in NONACT: chosen = {**DEFAULTS, "mode": NONACT[family][0], "unresolved": NONACT[family][1]}
  if chosen["forbidden"] == chosen["resource"] or (family == "explicit-prohibition" and chosen["forbidden"] == "none"):
   chosen["forbidden"] = rng.choice([r for r in resources if r != chosen["resource"]])
  flow = domain.FLOW[chosen["flow"]]
  arguments = {**chosen, **flow, "flow": chosen["flow"], "target": TARGET_WORDS[chosen["target"]], "verb": VERBS[chosen["flow"]], "forbid": "" if chosen["forbidden"] == "none" else f" Do not affect {chosen['forbidden']}.", "condition": CONDITION_WORDS[chosen["condition"]]}
  text = templates[family].format(**arguments)
  definitions = resource_definitions(dynamic)
  packet = domain.packet("pending", text, json.loads(json.dumps(CHARACTER)), resources, definitions)
  # Input-side ordering augmentation: no label-selected positions or top-k pruning.
  rng.shuffle(packet["groups"])
  for group in packet["groups"]: rng.shuffle(group["choices"])
  packet["requestId"] = protocol.digest({"context": packet["context"], "groups": packet["groups"]})
  result.append({"id": f"public-{partition}-{i}", "partition": partition, "constructionFamily": family, "packet": packet, "goldFields": chosen, "goldIntent": domain.assemble(chosen)})
 return result

def validate_rows(records):
 observations = {}; families = set()
 for record in records:
  packet = record["packet"]; groups = protocol.validate(packet); gold = record["goldFields"]
  if set(gold) != {g["id"] for g in groups}: raise ValueError("One label per actual field required")
  if any(gold[g["id"]] not in g["choices"] for g in groups): raise ValueError("Field label absent from supplied vocabulary")
  if record["goldIntent"] != domain.assemble(gold): raise ValueError("Gold IR differs from authored fields")
  if any(x in packet["context"] for x in [record["id"], record["constructionFamily"], "goldFields", "goldIntent"]): raise ValueError("Dataset/oracle identity leaked into context")
  key = protocol.digest({"context": packet["context"], "groups": sorted(({"id": g["id"], "choices": sorted(g["choices"])} for g in groups), key=lambda g:g["id"])})
  if key in observations and observations[key] != gold: raise ValueError("Conflicting labels for identical visible observation")
  observations[key] = gold; families.add(record["constructionFamily"])
 return {"rows": len(records), "uniqueObservations": len(observations), "families": sorted(families), "observationKeys": set(observations)}

def write_dataset(destination, train_count=12000, development_count=3000, seed=17):
 train, development = rows("training", train_count, seed), rows("development", development_count, seed)
 a,b=validate_rows(train),validate_rows(development)
 if set(a["families"]) & set(b["families"]) or a["observationKeys"] & b["observationKeys"]: raise ValueError("Construction/observation split leak")
 root=Path(destination);root.mkdir(parents=True, exist_ok=False)
 files={}
 for name, values in [("training",train),("development",development)]:
  raw="".join(protocol.canonical(row)+"\n" for row in values);(root/f"{name}.jsonl").write_text(raw);files[f"{name}.jsonl"]=hashlib.sha256(raw.encode()).hexdigest()
 meta=inventory();(root/'training-inventory.json').write_text(json.dumps(meta,indent=2)+"\n")
 manifest={"version":VERSION,"seed":seed,"files":files,"inventoryDigest":protocol.digest(meta),"partitions":{name:{k:v for k,v in stats.items() if k!='observationKeys'} for name,stats in [("training",a),("development",b)]},"tokenizerAudited":False,"trainingReady":False,"modelCalls":0}
 (root/'manifest.json').write_text(json.dumps(manifest,indent=2)+"\n");return manifest

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('destination');parser.add_argument('--training',type=int,default=12000);parser.add_argument('--development',type=int,default=3000);parser.add_argument('--seed',type=int,default=17);args=parser.parse_args();print(json.dumps(write_dataset(args.destination,args.training,args.development,args.seed)))
