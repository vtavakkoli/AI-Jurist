import copy
import unittest
from pathlib import Path
from ai_jurist.core import *
from ai_jurist.benchmark import benchmark

class TestJurist(unittest.TestCase):
    def setUp(self):
        self.s = load(Path(__file__).resolve().parents[1]/"examples/interpretation.json")
        self.b = compile_policy(self.s)
        self.f = {"action":"send_external","context.impact":"low","context.classification":"protected","context.stop":"clear","context.emergency":"no"}
    def test_equivalence(self):
        p = verify(self.s,self.b)
        self.assertTrue(p["equivalent"])
        self.assertEqual(p["states_checked"],192)
    def test_independent_hand_cases(self):
        cases = [
            ({}, [], "deny"),
            ({"context.emergency":"yes"}, [], "review"),
            ({"context.emergency":"yes"}, ["emergency_authorization"], "allow"),
            ({"context.emergency":"yes","context.impact":"high"}, ["emergency_authorization"], "review"),
            ({"context.emergency":"yes","context.stop":"requested"}, ["emergency_authorization"], "deny"),
            ({"action":"read"}, ["policy_reference"], "allow"),
            ({"action":"execute"}, [], "review"),
        ]
        for change,e,want in cases:
            f = {**self.f,**change}
            with self.subTest(f=f,e=e):
                self.assertEqual(reference(self.s,f,set(e))[0],want)
                self.assertEqual(candidate(self.b,f,set(e))[0],want)
    def test_missing_unknown(self):
        f = dict(self.f)
        del f["context.stop"]
        self.assertEqual(candidate(self.b,f,set())[0],"review")
        self.assertEqual(candidate(self.b,{**self.f,"action":"new"},set())[0],"review")
    def test_mutation(self):
        self.assertEqual(benchmark(self.s)["mutation_score"],1.0)
    def test_review_binding(self):
        approvals = [{"role":r,"reviewer":r+"-fixture","decision":"approve","interpretation_sha256":digest(self.s),"bundle_sha256":digest(self.b)} for r in ("jurist","engineer")]
        self.assertEqual(release_lab(self.s,self.b,approvals)["mode"],"isolated-research-only")
        approvals[0]["bundle_sha256"]="stale"
        with self.assertRaises(ValueError):
            release_lab(self.s,self.b,approvals)
    def test_metadata(self):
        self.b["policy"]["effective_from"]="2099-01-01"
        with self.assertRaises(ValueError):
            verify(self.s,self.b)
    def test_provenance(self):
        self.assertEqual(review_packet(self.s,self.b)["review_status"],"pending independent jurist and engineer review")
    def test_invalid_domain(self):
        self.s["domains"]["action"].append("read")
        with self.assertRaises(ValueError):
            compile_policy(self.s)
if __name__=="__main__":
    unittest.main()
