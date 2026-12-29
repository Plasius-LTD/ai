import unittest
from protocol import VERSION, digest, pack, score, select, validate

class Tokenizer:
    def encode(self, text, add_special_tokens=False):
        return list(text.encode())


def packet():
    return {"version": VERSION, "requestId": "public-protocol-only", "context": "Original request, unchanged.", "groups": [{"id": "flow", "choices": ["target-to-actor", "actor-to-target"]}, {"id": "resource", "choices": ["heat", "charge", "new-concept"]}], "maxTokens": 4096, "budgetMs": 250}


class ProtocolTests(unittest.TestCase):
    def test_original_context_and_all_dynamic_choices_are_encoded(self):
        p = packet(); encoded = pack(p, Tokenizer())
        text = bytes(encoded["tokens"]).decode()
        self.assertTrue(text.startswith(p["context"]))
        self.assertIn("new-concept", text)
        self.assertEqual(encoded["ranges"], [[0, 2], [2, 5]])
        self.assertEqual(encoded["positions"][-1], len(encoded["tokens"]) - 1)
        self.assertEqual(encoded["packetDigest"], digest(p))

    def test_independent_group_selections_no_cross_group_softmax(self):
        self.assertEqual(select(packet(), [1, 2, 20, 30, 40]), {"flow": "actor-to-target", "resource": "new-concept"})
        for scores in ([1, 1, 2, 3, 4], [1, 2], [1, 2, 3, 4, float("nan")]):
            with self.assertRaises(ValueError): select(packet(), scores)

    def test_no_truncation_or_relaxed_deadline(self):
        p = packet();p["maxTokens"] = 10
        with self.assertRaises(ValueError): pack(p, Tokenizer())
        for value in [251, True, float("nan"), 0]:
            p = packet();p["budgetMs"] = value
            with self.assertRaises(ValueError): validate(p)

    def test_single_forward_and_full_token_accounting(self):
        calls = []
        def forward(p): calls.append(p);return [1, 2, 3, 4, 5]
        ticks = iter([0, .001, .002])
        result = score(packet(), Tokenizer(), forward, lambda: next(ticks))
        self.assertEqual(len(calls), 1)
        self.assertEqual(result["backbonePasses"], 1)
        self.assertEqual(result["generatedTokens"], 0)
        self.assertEqual(result["inputTokens"], len(calls[0]["tokens"]))

    def test_late_model_output_is_never_admitted(self):
        ticks = iter([0, .001, .251])
        result = score(packet(), Tokenizer(), lambda _: [1, 2, 3, 4, 5], lambda: next(ticks))
        self.assertTrue(result["timedOut"])

    def test_duplicate_and_extra_protocol_fields_rejected(self):
        p = packet();p["groups"].append(p["groups"][0])
        with self.assertRaises(ValueError): validate(p)
        p = packet();p["gold"] = "must-not-reach-model"
        with self.assertRaises(ValueError): validate(p)

if __name__ == "__main__": unittest.main()
