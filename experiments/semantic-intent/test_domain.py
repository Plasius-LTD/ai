import unittest
from domain import RESOURCES, FLOW, SHAPES, STRENGTHS, REACH, DURATION, assemble, packet
from protocol import validate

class DomainTests(unittest.TestCase):
    def test_exactly_30000_composable_recipes(self):
        self.assertEqual(len(FLOW)*len(RESOURCES)*len(SHAPES)*len(STRENGTHS)*len(REACH)*len(DURATION), 30000)

    def test_role_reversal_condition_and_prohibition_preserved(self):
        selected = dict(mode="act", flow="inbound", resource="heat", shape="ball", strength="3", reach="near", duration="brief", target="nearest-enemy", forbidden="cold", condition="raining", unresolved="none")
        result = assemble(selected)
        self.assertEqual(result["desired"][0]["source"], "target")
        self.assertEqual(result["desired"][0]["destination"], "actor")
        self.assertEqual(result["conditions"], [{"key": "weather.raining", "equals": True}])
        self.assertEqual(result["forbidden"], [{"resource": "cold"}])
        selected["flow"] = "outbound"
        self.assertEqual(assemble(selected)["desired"][0]["source"], "actor")

    def test_new_definitions_pass_to_model_without_gold(self):
        resources = [*RESOURCES[:-1], "velith"]
        p = packet("new", "Use velith", {}, resources, [{"id": "velith", "definition": "A fictional phase-current supplied by the world"}])
        validate(p)
        self.assertIn("velith", p["context"])
        self.assertEqual(p["groups"][2]["choices"][-1], "velith")
        self.assertNotIn("expected", p)

if __name__ == "__main__": unittest.main()
