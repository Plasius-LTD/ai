"""CPU contracts for instruction-only trials, never language-accuracy tests."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import context_profiles as profiles
import dataset
import protocol
import training
from test_training import Tokenizer


class ContextProfileTests(unittest.TestCase):
    def fixture(self, root):
        source = root / "source"
        dataset.write_dataset(source, 16, 12)
        return source, profiles.sha(source / "manifest.json")

    def test_profiles_are_explicit_static_and_return_detached_declarations(self):
        for name in ["authorization-context.v1", "field-context.v1"]:
            a = profiles.declaration(name)
            self.assertEqual(a["id"], name)
            self.assertEqual(a["textSha256"], protocol.digest(a["text"]))
            a["text"] = "changed"
            self.assertNotEqual(profiles.declaration(name)["text"], "changed")
        for value in ["unknown", "", None, True, []]:
            with self.assertRaises(ValueError): profiles.declaration(value)

    def test_every_profile_preserves_literal_input_menus_order_cap_and_deadline(self):
        packet = dataset.rows("training", 8)[0]["packet"]
        original = copy.deepcopy(packet)
        for name in profiles.PROFILE_IDS:
            result = profiles.apply(packet, name)
            self.assertEqual(packet, original)
            self.assertEqual(set(result), set(packet))
            self.assertTrue(result["context"].endswith(packet["context"]))
            self.assertEqual(result["context"], profiles.declaration(name)["text"] + packet["context"])
            self.assertNotEqual(result["requestId"], packet["requestId"])
            self.assertEqual(result, profiles.apply(packet, name))
            for key in ["version", "groups", "maxTokens", "budgetMs"]:
                self.assertEqual(result[key], packet[key])
            before, after = protocol.pack(packet, Tokenizer()), protocol.pack(result, Tokenizer())
            self.assertEqual(before["ranges"], after["ranges"])
            self.assertEqual(before["tokens"][before["contextTokens"]:], after["tokens"][after["contextTokens"]:])
            result["groups"][0]["choices"].reverse()
            self.assertEqual(packet, original)

    def test_profile_does_not_choose_from_request_words_or_gold(self):
        base = dataset.rows("training", 8)[0]["packet"]
        for text in ["Cancel my request", "Perform the effect", "?", "Do not wait", "the word act appears in history"]:
            p = {**base, "context": text}
            for name in profiles.PROFILE_IDS:
                out = profiles.apply(p, name)
                self.assertEqual(out["context"], profiles.declaration(name)["text"] + text)
                self.assertEqual(out["groups"], base["groups"])
                self.assertNotIn("selected", set(out))
                self.assertNotIn("confidence", out)
        q = copy.deepcopy(base); q["groups"].reverse()
        self.assertNotEqual(profiles.apply(base, profiles.PROFILE_IDS[0])["requestId"], profiles.apply(q, profiles.PROFILE_IDS[0])["requestId"])

    def test_invalid_packets_and_oversized_context_are_rejected_without_truncation(self):
        base = dataset.rows("training", 8)[0]["packet"]
        for p in [{**base, "budgetMs": 251}, {**base, "maxTokens": 0}, {**base, "groups": base["groups"][:-1]}, {**base, "context": "x" * 65536}]:
            with self.assertRaises(ValueError): profiles.apply(p, profiles.PROFILE_IDS[0])

    def test_writer_preserves_all_rows_fields_ir_and_original_source_bytes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); source, seal = self.fixture(root)
            original = {p.name: p.read_bytes() for p in source.iterdir()}
            for i, name in enumerate(profiles.PROFILE_IDS):
                dest = root / f"trial-{i}"
                m = profiles.write_dataset(source, dest, name, seal)
                self.assertFalse(m["qualified"]); self.assertEqual(m["resourceWindow"], "pending")
                self.assertEqual(m["modelCalls"], 0)
                self.assertEqual(m, profiles.verify_prepared(dest, source, seal))
                self.assertIn("context_profiles.py", m["generatorSources"])
                for part in ["training", "development"]:
                    before, after = training.read_rows(source / f"{part}.jsonl"), training.read_rows(dest / f"{part}.jsonl")
                    self.assertEqual(len(before), len(after))
                    for a, b in zip(before, after):
                        self.assertEqual(b["packet"], profiles.apply(a["packet"], name))
                        self.assertEqual({k:v for k,v in a.items() if k != "packet"}, {k:v for k,v in b.items() if k != "packet"})
                files = {p.name:p.read_bytes() for p in dest.iterdir()}
                with self.assertRaises(FileExistsError): profiles.write_dataset(source, dest, name, seal)
                self.assertEqual(files, {p.name:p.read_bytes() for p in dest.iterdir()})
            self.assertEqual(original, {p.name:p.read_bytes() for p in source.iterdir()})

    def test_wrong_manifest_and_source_drift_never_create_an_output(self):
        for which in ["seal", "training.jsonl", "development.jsonl", "training-inventory.json", "manifest.json"]:
            with self.subTest(which=which), tempfile.TemporaryDirectory() as td:
                root=Path(td); source,seal=self.fixture(root); dest=root/"trial"
                if which == "seal": seal="0"*64
                else:
                    p=source/which; p.write_text(p.read_text()+" ")
                with self.assertRaises(ValueError): profiles.write_dataset(source,dest,profiles.PROFILE_IDS[0],seal)
                self.assertFalse(dest.exists())

    def test_invalid_seals_and_nested_destinations_cannot_touch_source(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);source,seal=self.fixture(root)
            for bad in [None,True,"", "x"*64]:
                with self.assertRaises(ValueError):profiles.write_dataset(source,root/"trial",profiles.PROFILE_IDS[0],bad)
            with self.assertRaises(ValueError):profiles.write_dataset(source,source/"nested",profiles.PROFILE_IDS[0],seal)
            self.assertFalse((source/"nested").exists())
            dest=root/"dangling";dest.symlink_to(root/"missing")
            with self.assertRaises(FileExistsError):profiles.write_dataset(source,dest,profiles.PROFILE_IDS[0],seal)

    def test_input_layout_symlinks_bounds_and_other_partition_manifests_are_rejected(self):
        for case in ["extra", "root-link", "file-link", "bytes", "partition", "inventory", "row-id", "row-partition", "duplicate-id"]:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as td:
                root=Path(td); source,seal=self.fixture(root); dest=root/"trial"
                if case=="extra": (source/"private-bank.jsonl").write_text("must not read")
                elif case=="root-link":
                    p=root/"link";p.symlink_to(source,target_is_directory=True);source=p
                elif case=="file-link":
                    p=source/"training.jsonl";p.rename(root/"rows");p.symlink_to(root/"rows")
                elif case in ["row-id", "row-partition", "duplicate-id"]:
                    rows=training.read_rows(source/"training.jsonl")
                    if case=="row-id":rows[0]["id"]="private-training-0"
                    elif case=="row-partition":rows[0]["partition"]="calibration"
                    else:rows[1]["id"]=rows[0]["id"]
                    (source/"training.jsonl").write_text("".join(protocol.canonical(r)+"\n" for r in rows))
                    m=json.loads((source/"manifest.json").read_text());m["files"]["training.jsonl"]=profiles.sha(source/"training.jsonl")
                    (source/"manifest.json").write_text(json.dumps(m));seal=profiles.sha(source/"manifest.json")
                elif case in ["partition", "inventory"]:
                    m=json.loads((source/"manifest.json").read_text())
                    if case=="partition":m["partitions"]["calibration"]=m["partitions"].pop("development")
                    else:
                        inv=json.loads((source/"training-inventory.json").read_text());inv["privateDataRead"]=True
                        (source/"training-inventory.json").write_text(json.dumps(inv));m["inventoryDigest"]=protocol.digest(inv)
                    (source/"manifest.json").write_text(json.dumps(m));seal=profiles.sha(source/"manifest.json")
                with patch.object(profiles,"MAX_FILE_BYTES",1 if case=="bytes" else profiles.MAX_FILE_BYTES):
                    with self.assertRaises(ValueError):profiles.write_dataset(source,dest,profiles.PROFILE_IDS[0],seal)
                self.assertFalse(dest.exists())

    def test_prepared_drift_or_rehashed_gold_repair_cannot_pass_verification(self):
        for case in ["output", "source", "profile", "sources", "resource", "gold", "inventory"]:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as td:
                root=Path(td);source,seal=self.fixture(root);dest=root/"trial"
                profiles.write_dataset(source,dest,profiles.PROFILE_IDS[0],seal)
                m=json.loads((dest/"manifest.json").read_text())
                if case=="output":(dest/"development.jsonl").write_text("changed")
                elif case=="source":(source/"development.jsonl").write_text("changed")
                elif case=="profile":m["profile"]["text"]="altered"
                elif case=="sources":m["generatorSources"]["context_profiles.py"]="0"*64
                elif case=="resource":m["qualified"]=True
                elif case=="inventory":
                    p=dest/"training-inventory.json";p.write_text("{}");m["files"][p.name]=profiles.sha(p)
                else:
                    rows=training.read_rows(dest/"training.jsonl");rows[0]["goldFields"]["strength"]="9"
                    (dest/"training.jsonl").write_text("".join(protocol.canonical(r)+"\n" for r in rows));m["files"]["training.jsonl"]=profiles.sha(dest/"training.jsonl")
                (dest/"manifest.json").write_text(json.dumps(m))
                with self.assertRaises(ValueError):profiles.verify_prepared(dest,source,seal)


if __name__ == "__main__": unittest.main()
