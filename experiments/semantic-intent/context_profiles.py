"""CPU-only instruction profiles; no model, decision, fit or resource authority."""
import copy
import json
from pathlib import Path
import re
import domain
import dataset
import protocol
import training

VERSION = "public-role-context-preparation.v1"
PROFILE_IDS = ("authorization-context.v1", "field-context.v1")
MAX_FILE_BYTES = 256 * 1024 * 1024
FILES = {"manifest.json", "training.jsonl", "development.jsonl", "training-inventory.json"}
sha = training.sha

AUTHORIZATION = (
    "Semantic field definitions, applied to the current original request:\n"
    "mode: act means current permission to execute a sufficiently specified effect. "
    "wait means no current permission to act, including withdrawn permission, "
    "cancellation, information questions and historical reports. "
    "clarify means an action is requested but essential meaning is unspecified; "
    "a complete instruction expressed indirectly is still an instruction. "
    "Mentioning an action is not itself permission to perform it.\n"
    "unresolved: unknown means essential requested meaning is missing; none means "
    "there is no missing meaning. Waiting does not itself require clarification.\n"
)
FIELDS = (
    "flow: the desired operation and direction, as defined by the supplied vocabulary.\n"
    "resource: the desired effect's literal resource identity, preserving defined novel names.\n"
    "shape, strength, reach, duration: the desired effect's specified shape, magnitude, "
    "range and duration, not values merely mentioned elsewhere.\n"
    "target: the intended recipient or selection policy; preserve named, selected, "
    "relative and affiliation roles from the supplied vocabulary.\n"
    "forbidden: the resource explicitly excluded from effects; none if absent. "
    "A prohibited resource is not the desired resource.\n"
    "condition: the stated predicate with its original polarity; none if absent. "
    "Do not assume that a stated predicate currently holds.\n"
    "For wait or clarify, the experiment's unused fields have these canonical labels "
    "(still select every field; unresolved retains its own meaning): "
    + protocol.canonical({k: v for k, v in dataset.DEFAULTS.items() if k not in {"mode", "unresolved"}})
    + ".\n"
)


def declaration(profile_id):
    if not isinstance(profile_id, str) or profile_id not in PROFILE_IDS:
        raise ValueError("Explicit declared context profile required")
    text = AUTHORIZATION + (FIELDS if profile_id == PROFILE_IDS[1] else "")
    text += "Interpret the complete original input below; choose every supplied field.\n"
    return {"id": profile_id, "text": text, "textSha256": protocol.digest(text)}


def apply(packet, profile_id):
    profile = declaration(profile_id)
    groups = protocol.validate(packet)
    if {g["id"] for g in groups} != {g["id"] for g in domain.groups()}:
        raise ValueError("All eleven original fields required")
    result = copy.deepcopy(packet)
    result["context"] = profile["text"] + packet["context"]
    result["requestId"] = protocol.digest({"profile": profile, "sourcePacketDigest": protocol.digest(packet)})
    protocol.validate(result)  # Reject the full input if it exceeds the existing cap.
    return result


def _root(path):
    root = Path(path)
    if root.is_symlink() or not root.is_dir() or {p.name for p in root.iterdir()} != FILES:
        raise ValueError("Exact four-file authored dataset required; no bank discovery")
    if any(p.is_symlink() or not p.is_file() or not 0 < p.stat().st_size <= MAX_FILE_BYTES for p in root.iterdir()):
        raise ValueError("Bounded regular dataset files required")
    return root.resolve()


def _stats(rows):
    return {k: v for k, v in dataset.validate_rows(rows).items() if k != "observationKeys"}


def _public(source, expected_manifest_sha256):
    if not isinstance(expected_manifest_sha256, str) or not re.fullmatch("[0-9a-f]{64}", expected_manifest_sha256):
        raise ValueError("Previously bound public manifest SHA256 required")
    root = _root(source)
    if sha(root / "manifest.json") != expected_manifest_sha256:
        raise ValueError("Public source manifest drift")
    manifest = json.loads((root / "manifest.json").read_text())
    inventory = dataset.inventory()
    if (manifest.get("version") != dataset.VERSION or set(manifest.get("partitions", {})) != {"training", "development"}
            or manifest.get("modelCalls") != 0 or manifest.get("inventoryDigest") != protocol.digest(inventory)
            or (root / "training-inventory.json").read_text() != json.dumps(inventory, indent=2) + "\n"
            or set(manifest.get("files", {})) != {"training.jsonl", "development.jsonl"}):
        raise ValueError("Only the original public authored data schema is accepted")
    if any(sha(root / name) != value for name, value in manifest["files"].items()):
        raise ValueError("Public source row bytes drifted")
    records = {}
    for part, maximum in [("training", 12000), ("development", 3000)]:
        rows = training.read_rows(root / (part + ".jsonl"))
        if any(not isinstance(r, dict) or r.get("partition") != part or not isinstance(r.get("id"), str)
               or not re.fullmatch("public-" + part + r"-\d{1,8}", r["id"]) for r in rows):
            raise ValueError("Only named public training/development rows are accepted")
        if not 0 < len(rows) <= maximum or len({r["id"] for r in rows}) != len(rows):
            raise ValueError("Bounded nonempty rows with unique identities required")
        if _stats(rows) != manifest["partitions"][part]:
            raise ValueError("Original partition inventory drift")
        records[part] = rows
    training.verify_split(records["training"], records["development"])
    return records, {name: sha(root / name) for name in sorted(FILES)}


def _sources():
    here = Path(__file__).resolve().parent
    return {name: sha(here / name) for name in ["context_profiles.py", "domain.py", "dataset.py", "protocol.py", "training.py"]}


def _rows(records, profile_id):
    result = copy.deepcopy(records)
    for row in result:
        row["packet"] = apply(row["packet"], profile_id)
    return result


def write_dataset(source, destination, profile_id, expected_manifest_sha256):
    profile = declaration(profile_id)
    dest = Path(destination)
    if dest.exists() or dest.is_symlink():
        raise FileExistsError("New immutable destination required")
    if Path(source).resolve() in dest.resolve().parents:
        raise ValueError("Output cannot modify the public source inventory")
    records, source_files = _public(source, expected_manifest_sha256)
    transformed = {part: _rows(rows, profile_id) for part, rows in records.items()}
    training.verify_split(transformed["training"], transformed["development"])
    dest.mkdir(parents=True, exist_ok=False, mode=0o700)
    files = {}
    for part, rows in transformed.items():
        name = part + ".jsonl"
        (dest / name).write_text("".join(protocol.canonical(r) + "\n" for r in rows))
        files[name] = sha(dest / name)
    inventory = {**dataset.inventory(), "contextProfile": profile, "sourceManifestSha256": expected_manifest_sha256}
    (dest / "training-inventory.json").write_text(json.dumps(inventory, indent=2) + "\n")
    files["training-inventory.json"] = sha(dest / "training-inventory.json")
    manifest = {"version": VERSION, "profile": profile, "sourceFiles": source_files,
                "generatorSources": _sources(), "files": files,
                "partitions": {part: _stats(rows) for part, rows in transformed.items()},
                "resourceWindow": "pending", "modelCalls": 0, "qualified": False}
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    for p in dest.iterdir():
        p.chmod(0o600)
    return verify_prepared(dest, source, expected_manifest_sha256)


def verify_prepared(destination, source, expected_manifest_sha256):
    records, source_files = _public(source, expected_manifest_sha256)
    root = _root(destination)
    manifest = json.loads((root / "manifest.json").read_text())
    profile = declaration(manifest.get("profile", {}).get("id"))
    if (manifest.get("version") != VERSION or manifest.get("profile") != profile
            or manifest.get("sourceFiles") != source_files or manifest.get("generatorSources") != _sources()
            or manifest.get("resourceWindow") != "pending" or manifest.get("qualified") is not False
            or type(manifest.get("modelCalls")) is not int or manifest["modelCalls"] != 0
            or set(manifest.get("files", {})) != FILES - {"manifest.json"}):
        raise ValueError("Profile, source or non-authoritative preparation declaration drift")
    if any(sha(root / name) != value for name, value in manifest["files"].items()):
        raise ValueError("Prepared output bytes drifted")
    expected_inventory = {**dataset.inventory(), "contextProfile": profile, "sourceManifestSha256": expected_manifest_sha256}
    if protocol.canonical(json.loads((root / "training-inventory.json").read_text())) != protocol.canonical(expected_inventory):
        raise ValueError("Prepared inventory drift")
    for part, original in records.items():
        rows = training.read_rows(root / (part + ".jsonl"))
        if rows != _rows(original, profile["id"]) or _stats(rows) != manifest.get("partitions", {}).get(part):
            raise ValueError("Original row, menu, label, IR or split changed")
    return manifest
