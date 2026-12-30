import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_data import load_data, validate, validate_project, ROOT
from simulate_events import Simulation, phase, REGIONS
import json

class DataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_data()
        cls.defs = json.loads((ROOT / "schemas/event.schema.json").read_text())["$defs"]

    def test_project_valid(self):
        counts = validate_project()
        self.assertGreaterEqual(counts["AmbientNews"], 30)
        self.assertGreaterEqual(counts["HistoricalNews"], 30)
        self.assertGreaterEqual(counts["SystemEvent"], 36)
        self.assertEqual(counts["EventChain"], 6)

    def test_category_counts(self):
        for category in ("chip", "energy", "industry", "labor", "info", "governance"):
            self.assertGreaterEqual(sum(e["category"] == category for e in self.data["SystemEvent"]), 6)

    def test_invalid_schema_data_rejected(self):
        item = copy.deepcopy(self.data["AmbientNews"][0])
        item["content_type"] = "history"
        with self.assertRaises(ValueError):
            validate(item, self.defs["AmbientNews"], self.defs)

    def test_unknown_fields_rejected(self):
        item = dict(self.data["SystemEvent"][0], unknown=True)
        with self.assertRaises(ValueError):
            validate(item, self.defs["SystemEvent"], self.defs)

    def test_invalid_numeric_types_rejected(self):
        item = dict(self.data["AmbientNews"][0], weight=True)
        with self.assertRaises(ValueError):
            validate(item, self.defs["AmbientNews"], self.defs)

    def test_phase_boundaries(self):
        self.assertEqual([phase(m) for m in (1, 24, 25, 48, 49, 84, 85, 120)],
                         [1, 1, 2, 2, 3, 3, 4, 4])

    def test_seed_reproducibility(self):
        self.assertEqual(Simulation(42).run(), Simulation(42).run())

    def test_full_run_limits(self):
        r = Simulation(42).run()
        self.assertEqual(r["months"], 120)
        months = [e["month"] for e in r["events"]]
        self.assertEqual(len(months), len(set(months)))
        self.assertTrue(r["events"])
        self.assertTrue(r["history"])
        for value in r["global_stats"].values():
            self.assertTrue(0 <= value <= 100)

    def test_cooldown_and_once(self):
        s = Simulation(1)
        e = s.events["evt_energy_005"]
        s.month = 50
        s.last[(e["id"], REGIONS[0])] = 40
        self.assertFalse(s.eligible(e, REGIONS[0]))
        s.month = 58
        self.assertTrue(s.eligible(e, REGIONS[0]))
        once = s.events["evt_energy_001"]
        s.last[(once["id"], REGIONS[0])] = 1
        self.assertFalse(s.eligible(once, REGIONS[0]))

    def test_exclusive_group(self):
        s = Simulation(1)
        e = s.events["evt_industry_003"]
        s.groups.add(e["exclusive_group"])
        self.assertFalse(s.eligible(e, None))

    def test_modifier_expiry_and_clamp(self):
        s = Simulation(1)
        s.month = 10
        s.effect({"kind":"modifier","scope":"region","key":"energy_supply",
                  "amount":10,"duration_months":2}, REGIONS[0], "test")
        before = s.stat("region", "energy_supply", REGIONS[0])
        self.assertEqual(before, s.regions[REGIONS[0]]["energy_supply"] + 10)
        s.step()
        s.step()
        self.assertFalse(s.modifiers)
        s.effect({"kind":"add","scope":"global","key":"public_trust","amount":100}, None, "test")
        self.assertEqual(s.global_stats["public_trust"], 100)

    def test_chain_branch_and_completion(self):
        s = Simulation(7)
        s.month = 30
        s.regions[REGIONS[0]]["energy_supply"] = 30
        root = s.events["evt_energy_001"]
        s.settle(root, REGIONS[0])
        self.assertEqual(s.queue[0]["event"], "evt_energy_002")
        self.assertEqual(s.queue[0]["due"], 32)
        for _ in range(4):
            s.step()
        self.assertIn("evt_energy_004", [e["event"] for e in s.log])

    def test_alternate_chain_branch(self):
        s = Simulation(7)
        s.month = 30
        s.regions[REGIONS[0]]["energy_supply"] = 80
        s.settle(s.events["evt_energy_001"], REGIONS[0])
        self.assertEqual(s.queue[0]["event"], "evt_energy_003")

    def test_mvp_closed(self):
        s = Simulation(4, mvp=True)
        for c in s.chains.values():
            self.assertTrue(set(c["event_ids"]) <= set(s.events))
        self.assertEqual(len(s.events), 12)
        self.assertEqual(len(s.ambient), 10)

    def test_tech_and_flags(self):
        s = Simulation(1)
        self.assertFalse(s.condition({"kind":"tech","id":"tech_open_weights"}))
        s.month = 29
        s.step()
        self.assertTrue(s.condition({"kind":"tech","id":"tech_open_weights"}))
        s.effect({"kind":"flag","id":"test_flag","value":True}, None, "test")
        self.assertTrue(s.condition({"kind":"flag","id":"test_flag","value":True}))

    def test_stop_at_end(self):
        s = Simulation(1)
        s.run()
        before = (len(s.log), s.rng.getstate())
        self.assertFalse(s.step())
        self.assertEqual(before, (len(s.log), s.rng.getstate()))

if __name__ == "__main__":
    unittest.main()
