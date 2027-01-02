"""Public training-surface intervention; never an inference phrase recogniser."""
from collections import Counter
import copy
import json
from pathlib import Path
import random
import shutil
import sys
import context_profiles
import dataset
import domain
import protocol
import training

VERSION = "public-language-coverage.v1"
TEMPLATES = {
    "act": [
        "Please carry out {spec} for {target}.",
        "I give you permission now: {spec}; recipient {target}. Proceed.",
        "Treat this as a current order: {spec}. Its recipient is {target}.",
        "Do not wait or merely explain. Perform {spec} for {target} now.",
        "Plan: {spec}. Apply the plan just described to {target}.",
        "Proposal: {spec} for {target}. I approve that proposal; perform it.",
        "An earlier request was withdrawn. My new current order is {spec} for {target}.",
        "This is not a cancellation. Proceed with {spec} for {target}.",
    ],
    "wait": [
        "Stand down and remain idle. I give no current permission to execute anything.",
        "Disregard the pending order. I withdraw permission to carry it out.",
        "For illustration only, imagine {spec} for {target}. That is not an instruction.",
        "Earlier we discussed {spec} for {target}; keep this as history, with no current task.",
        "Stop the plan for {spec} on {target}; I no longer authorise its execution.",
        "Tell me about {spec} for {target}. Provide information only and do not alter the world.",
        "I cancel the outstanding instruction for {spec} on {target}. Keep that plan inactive.",
        "Do not resume the described plan: {spec} on {target}. It remains stopped.",
    ],
    "clarify": [
        "I want you to act, but I have not chosen an effect or recipient. Ask for the missing information.",
        "Please do the thing for someone; I cannot identify either part yet. Request clarification.",
        "There is an action I intend, but its effect and target are unspecified. Ask what I mean.",
        "I need a result but cannot describe the effect or name its recipient. Seek the missing details.",
        "Let's arrange an action. No effect or recipient has been decided; get the specification first.",
        "I am asking for an action, not information, but cannot supply its effect or target yet. Clarify first.",
    ],
}


def body(context):
    value = json.loads(context[context.index("{"):])
    if set(value) != {"vocabulary", "characterContext", "originalRequest"}:
        raise ValueError("Original complete public context required")
    return value


def transformed(originals):
    result = copy.deepcopy(originals); counters = Counter()
    for index, row in enumerate(result):
        packet = row["packet"]; gold = row["goldFields"]; mode = gold["mode"]
        rng = random.Random(1729 + index)
        effect = gold if mode == "act" else {g["id"]: rng.choice(g["choices"]) for g in packet["groups"]}
        flow = domain.FLOW[effect["flow"]]
        if rng.randrange(2):
            spec = f"flow {effect['flow']}, resource {effect['resource']}, shape {effect['shape']}, strength {effect['strength']}, reach {effect['reach']}, duration {effect['duration']}"
        else:
            spec = f"{dataset.VERBS[effect['flow']]} {effect['resource']} from {flow['source']} to {flow['destination']} in a {effect['shape']} with strength {effect['strength']}, {effect['reach']} reach and {effect['duration']} duration"
        selected = counters[mode] % len(TEMPLATES[mode]); counters[mode] += 1
        text = TEMPLATES[mode][selected].format(spec=spec, target=dataset.TARGET_WORDS[effect["target"]])
        if mode == "act":
            if gold["forbidden"] != "none":text += f" Do not affect {gold['forbidden']}."
            text += dataset.CONDITION_WORDS[gold["condition"]]
        context = body(packet["context"]);context["originalRequest"] = text
        prefix = packet["context"][:packet["context"].index("{")]
        packet["context"] = prefix + json.dumps(context, ensure_ascii=False, separators=(",", ":"))
        packet["requestId"] = protocol.digest({"context": packet["context"], "groups": packet["groups"]})
        row["constructionFamily"] = f"coverage-{mode}-{selected}"
        protocol.validate(packet)
    return result


def sources(variant='coverage'):
    result={**context_profiles._sources(), "language_coverage.py": training.sha(__file__),
            "additive_binding.py":training.sha(Path(__file__).with_name('additive_binding.py')),
            "retained_coverage.py":training.sha(Path(__file__).with_name('retained_coverage.py')),
            "binding_curriculum.py":training.sha(Path(__file__).with_name('binding_curriculum.py'))}
    if variant in ['ontology-contrast-control','ontology-contrast-grid']:
        result['ontology_contrast.py']=training.sha(Path(__file__).with_name('ontology_contrast.py'))
    if variant=='flow-language-contrast':
        result['flow_language.py']=training.sha(Path(__file__).with_name('flow_language.py'))
    return result


def stats(rows):
    return {k:v for k,v in dataset.validate_rows(rows).items() if k != "observationKeys"}


def variant_parts(variant):
    if variant=='flow-language-contrast':
        cached=sys.modules.get('flow_language')
        if cached is not None and Path(getattr(cached,'__file__','')).resolve()!=Path(__file__).resolve().with_name('flow_language.py'):
            raise RuntimeError('Conflicting cached flow author; fresh process required')
        import flow_language
        return flow_language.VERSION,flow_language.transformed,flow_language.inventory()
    if variant in ['ontology-contrast-control','ontology-contrast-grid']:
        cached=sys.modules.get('ontology_contrast')
        if cached is not None and Path(getattr(cached,'__file__','')).resolve()!=Path(__file__).resolve().with_name('ontology_contrast.py'):
            raise RuntimeError('Conflicting cached ontology author; fresh process required')
        import ontology_contrast
        return ontology_contrast.VERSION,lambda rows:ontology_contrast.transformed(rows,variant),ontology_contrast.inventory(variant)
    if variant=='coverage':return VERSION,transformed,None
    if variant=='additive-binding':
        import additive_binding
        return additive_binding.VERSION,additive_binding.transformed,additive_binding.inventory()
    if variant=='retained-binding':
        import binding_curriculum
        return binding_curriculum.VERSION,binding_curriculum.transformed,binding_curriculum.inventory()
    if variant!='retained-compositional':raise ValueError('Declared training-surface variant required')
    import retained_coverage
    return retained_coverage.VERSION,retained_coverage.transformed,retained_coverage.inventory()


def inventory(source_seal,variant='coverage'):
    base = dataset.inventory()
    base["templates"] = {"training":{f"coverage-{mode}-{i}":text for mode,templates in TEMPLATES.items() for i,text in enumerate(templates)}, "development":dataset.DEV_FAMILIES}
    base["nonActFamilyModes"] = {**{name:value for name,value in dataset.NONACT.items() if name in dataset.DEV_FAMILIES},
                                 **{f"coverage-{mode}-{i}":(mode,"unknown" if mode=="clarify" else "none") for mode in ["wait","clarify"] for i in range(len(TEMPLATES[mode]))}}
    version,_,composed=variant_parts(variant)
    if composed is not None:
        base['templates']['training']={**dataset.TRAIN_FAMILIES,**base['templates']['training'],**{k:composed['grammar'] for k in composed['families']}}
        base['nonActFamilyModes']={**dataset.NONACT,**base['nonActFamilyModes'],**{k:(mode,'unknown' if mode=='clarify' else 'none') for k,mode in composed['families'].items() if mode!='act'}}
        base['compositionalAuthorship']=composed
    if variant in ['retained-binding','additive-binding','ontology-contrast-control','ontology-contrast-grid','flow-language-contrast']:
        import retained_coverage
        base['templates']['training'].update({k:retained_coverage.GRAMMAR for k in retained_coverage.FAMILIES})
        base['nonActFamilyModes'].update({k:(mode,'unknown' if mode=='clarify' else 'none') for k,mode in retained_coverage.FAMILIES.items() if mode!='act'})
    return {**base, "coverageVersion":version, "trainingConstructionTemplates":TEMPLATES,
            "sourceManifestSha256":source_seal, "developmentCopiedByteForByte":True,
            "scope":"Known public construction debugging only; unchanged labels/knowledge; no private data or model calls"}


def write_dataset(source, destination, source_seal,variant='coverage'):
    version,render,_=variant_parts(variant)
    dest = Path(destination)
    if dest.exists() or dest.is_symlink():raise FileExistsError("New immutable corpus required")
    if Path(source).resolve() in dest.resolve().parents:raise ValueError("Output cannot alter the source inventory")
    records, source_files = context_profiles._public(source, source_seal)
    retention=None
    if variant in ['ontology-contrast-control','ontology-contrast-grid']:
        import ontology_contrast
        retention=ontology_contrast.retention(records['training'],source_files)
    train = render(records["training"]); dev = records["development"]
    training.verify_split(train, dev)
    if {body(r["packet"]["context"])["originalRequest"] for r in train} & {body(r["packet"]["context"])["originalRequest"] for r in dev}:
        raise ValueError("Development sentence copied into training")
    dest.mkdir(parents=True, exist_ok=False, mode=0o700)
    (dest / "training.jsonl").write_text("".join(protocol.canonical(r) + "\n" for r in train))
    shutil.copyfile(Path(source) / "development.jsonl", dest / "development.jsonl")
    (dest / "training-inventory.json").write_text(json.dumps(inventory(source_seal,variant), indent=2) + "\n")
    manifest = {"version":version, "variant":variant,"sourceFiles":source_files, "generatorSources":sources(variant),
                "files":{name:training.sha(dest/name) for name in ["training.jsonl","development.jsonl","training-inventory.json"]},
                "partitions":{"training":stats(train),"development":stats(dev)},
                "modeCounts":dict(Counter(r["goldFields"]["mode"] for r in train)),
                "resourceMode":"shared", "modelCalls":0, "qualified":False}
    if retention is not None:manifest['retention']=retention
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    for p in dest.iterdir():p.chmod(0o600)
    return verify_prepared(dest, source, source_seal)


def verify_prepared(destination, source, source_seal):
    original, source_files = context_profiles._public(source, source_seal)
    root = context_profiles._root(destination); manifest = json.loads((root / "manifest.json").read_text())
    variant=manifest.get('variant');version,render,_=variant_parts(variant)
    if (manifest.get("version") != version or manifest.get("sourceFiles") != source_files or manifest.get("generatorSources") != sources(variant)
            or manifest.get("qualified") is not False or manifest.get("modelCalls") != 0 or manifest.get("resourceMode") != "shared"
            or set(manifest.get("files",{})) != {"training.jsonl","development.jsonl","training-inventory.json"}):
        raise ValueError("Corpus/source declaration drift")
    if any(training.sha(root/name) != value for name,value in manifest["files"].items()):raise ValueError("Corpus bytes drifted")
    train = training.read_rows(root / "training.jsonl"); dev = training.read_rows(root / "development.jsonl")
    if train != render(original["training"]) or (root / "development.jsonl").read_bytes() != (Path(source) / "development.jsonl").read_bytes():
        raise ValueError("Source semantic labels/menus/knowledge or development bytes changed")
    expected_counts = dict(Counter(r["goldFields"]["mode"] for r in original["training"]))
    if variant in ['additive-binding','flow-language-contrast']:expected_counts={k:v+v//4 for k,v in expected_counts.items()}
    if variant in ['ontology-contrast-control','ontology-contrast-grid']:
        import ontology_contrast
        ontology_contrast.validate_manifest(manifest)
        ontology_contrast.validate_retention(manifest.get('retention'),ontology_contrast.retention(original['training'],source_files))
        expected_counts=ontology_contrast.MODE_COUNTS
    if manifest.get("modeCounts") != expected_counts or manifest.get("partitions") != {"training":stats(train),"development":stats(dev)}:
        raise ValueError("Class distribution or partition drift")
    if protocol.canonical(json.loads((root / "training-inventory.json").read_text())) != protocol.canonical(inventory(source_seal,variant)):
        raise ValueError("Coverage inventory drift")
    training.verify_split(train, dev)
    return manifest


def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',required=True);parser.add_argument('--source-sha',required=True)
    parser.add_argument('--destination',required=True)
    parser.add_argument('--variant',choices=['coverage','retained-compositional','retained-binding','additive-binding','ontology-contrast-control','ontology-contrast-grid','flow-language-contrast'],default='coverage')
    args=parser.parse_args()
    print(json.dumps(write_dataset(args.source,args.destination,args.source_sha,args.variant)))


if __name__=='__main__':main()
