#!/usr/bin/env python3
"""Offline tests for AR-01-LR tools (classifier, runbook generator)."""
import copy
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

crit = load("criticality", "tools/criticality.py")
rb = load("build_runbook", "tools/build_runbook.py")
INV = json.loads((ROOT / "inventory/example_inventory.json").read_text())

def svc(sid, **kw):
    base = {"id": sid, "name": sid, "hosting": "onprem", "owner_role": "TI", "impact_ops": 0,
            "impact_safety_comms": 0, "impact_obligation": 0, "impact_financial": 0,
            "mtd_hours": 500, "rpo_hours": 24, "deps": [], "manual_workaround": {"exists": False, "tested": False},
            "ot_boundary": False, "validated_by_owner": True}
    base.update(kw)
    return base

class Classifier(unittest.TestCase):
    def test_example_inventory_valid(self):
        self.assertEqual(crit.validate(INV), [])

    def test_invariant_no_p1_depends_on_lower_without_tested_workaround(self):
        res = crit.classify(INV)
        cls = {r["id"]: r["class"] for r in res["services"]}
        by = {s["id"]: s for s in INV["services"]}
        for s in INV["services"]:
            if cls[s["id"]] == "P1":
                for d in s["deps"]:
                    wa = by[d]["manual_workaround"]
                    self.assertTrue(cls[d] == "P1" or (wa["exists"] and wa["tested"]), (s["id"], d))

    def test_elevation_and_tested_workaround(self):
        inv = {"services": [svc("A", impact_ops=3, mtd_hours=4, deps=["B"]), svc("B", mtd_hours=100)]}
        res = crit.classify(inv)
        self.assertEqual({r["id"]: r["class"] for r in res["services"]}["B"], "P1")
        inv2 = copy.deepcopy(inv)
        inv2["services"][1]["manual_workaround"] = {"exists": True, "tested": True}
        res2 = crit.classify(inv2)
        self.assertEqual({r["id"]: r["class"] for r in res2["services"]}["B"], "P3")
        self.assertIn("contingência manual testada", res2["inversions"][0]["resolution"])

    def test_cascading_elevation(self):
        inv = {"services": [svc("A", impact_ops=3, mtd_hours=4, deps=["B"]), svc("B", deps=["C"]), svc("C")]}
        cls = {r["id"]: r["class"] for r in crit.classify(inv)["services"]}
        self.assertEqual(cls, {"A": "P1", "B": "P1", "C": "P1"})

    def test_thresholds(self):
        self.assertEqual(crit.base_class(svc("x", impact_ops=3, mtd_hours=24))[0], "P1")
        self.assertEqual(crit.base_class(svc("x", impact_ops=3, mtd_hours=25))[0], "P2")
        self.assertEqual(crit.base_class(svc("x", impact_financial=2, mtd_hours=168))[0], "P2")
        self.assertEqual(crit.base_class(svc("x", impact_financial=1, mtd_hours=169))[0], "P3")

    def test_invalid_inventory_detected(self):
        inv = {"services": [svc("A", impact_ops=4, deps=["Z"]), svc("A")]}
        errs = crit.validate(inv)
        self.assertTrue(any("duplicate" in e for e in errs) and any("unknown dependency" in e for e in errs)
                        and any("impact_ops" in e for e in errs))

    def test_cycle_detected(self):
        inv = {"services": [svc("A", impact_ops=3, mtd_hours=1, deps=["B"]),
                            svc("B", impact_ops=3, mtd_hours=1, deps=["A"])]}
        with self.assertRaises(ValueError):
            crit.classify(inv)

    def test_flags_provisional_and_ot(self):
        res = crit.classify(INV)
        self.assertEqual(res["status"], "PROVISÓRIO")
        r3 = next(r for r in res["services"] if r["id"] == "SVC-03")
        self.assertTrue(any("FRONTEIRA OT" in f for f in r3["flags"]))

    def test_external_p1_strategy(self):
        r = next(r for r in crit.classify(INV)["services"] if r["id"] == "SVC-05")
        self.assertEqual((r["class"], r["strategy"]), ("P1", "R1-E"))

class Runbook(unittest.TestCase):
    def test_render(self):
        md = rb.render(INV, crit.classify(INV))
        self.assertIn("Não autoriza desconexão", md)
        self.assertIn("### Onda 1", md)
        self.assertIn("SVC-05 depende de SVC-08", md)
        self.assertNotIn("SVC-10 —", md.split("## P2 e P3")[0])

if __name__ == "__main__":
    unittest.main(verbosity=2)
