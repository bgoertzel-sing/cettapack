"""Quick unit tests for kernel/joint (stdlib unittest; needs build/libjsg.so).
Run from kernel/joint:  python3 -m unittest discover -s tests -t .
The full acceptance checks are s0_oracles.py and s1_check.py."""
import math, os, sys, unittest
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import jsg
from fixtures import randmodels
from oracles import enum_exact, enum_float, cutset_exact

CHAIN = {"card": [2, 2, 2], "factors": [{"vars": [0], "table": [0.7, 0.3]},
         {"vars": [0, 1], "table": [0.8, 0.2, 0.1, 0.9]}, {"vars": [1, 2], "table": [0.5, 0.5, 0.4, 0.6]}],
         "evidence": [[1, 1]], "queries": [0, 2], "pairs": [[0, 1, 2, 1]]}


class TestEvaluator(unittest.TestCase):
    def test_chain_by_hand(self):
        r = jsg.evaluate(CHAIN)
        self.assertAlmostEqual(r["marg"][0][1], 0.27 / 0.41, places=15)
        self.assertAlmostEqual(r["marg"][2][1], 0.6, places=15)
        self.assertAlmostEqual(r["pairs"][0], 0.27 / 0.41 * 0.6, places=15)
        self.assertAlmostEqual(r["logz"], math.log(0.41), places=14)

    def test_impossible_evidence(self):
        m = {"card": [2, 2], "factors": [{"vars": [0], "table": [1.0, 0.0]}, {"vars": [0, 1], "table": [1, 0, 0, 1]}],
             "evidence": [[1, 1]], "queries": [0], "pairs": []}
        self.assertTrue(jsg.evaluate(m).get("impossible"))

    def test_bad_query_rejected(self):
        with self.assertRaises(ValueError):
            jsg.Plan(dict(CHAIN, queries=[1]))   # observed variable

    def test_edit_equals_fresh(self):
        p = jsg.Plan(CHAIN); p.run([1]); p.set_obs(0, 0); r = p.run_dirty()
        f = jsg.evaluate(dict(CHAIN, evidence=[[1, 0]]))
        self.assertEqual(r["marg"], f["marg"])
        self.assertGreater(r["ndirty"], 0)

    def test_random_seeds_against_oracles(self):
        for s in randmodels.SEEDS[:25]:
            m = randmodels.generate(s)["model"]
            ex = enum_exact.solve(m)
            for fan, cap in ((0, 0), (2, 2)):
                r = jsg.evaluate(m, fan, cap)
                for q in m["queries"]:
                    for j in range(2):
                        self.assertLessEqual(abs(r["marg"][q][j] - float(ex["marg"][q][j])), 1e-12, (s, q))
                for a, b in zip(r["pairs"], ex["pairs"]):
                    self.assertLessEqual(abs(a - float(b)), 1e-12, s)


class TestOracles(unittest.TestCase):
    def test_oracles_agree_small(self):
        for s in randmodels.SEEDS[:25]:
            g = randmodels.generate(s); m = g["model"]
            ex, fl, cs = enum_exact.solve(m), enum_float.solve(m), cutset_exact.solve(m)
            for q in m["queries"]:
                self.assertEqual(ex["marg"][q], cs["marg"][q])
                self.assertLessEqual(max(abs(float(a) - b) for a, b in zip(ex["marg"][q], fl["marg"][q])), 1e-12)
            if "owner_variant" in g:
                om = g["owner_variant"]; oe, of = enum_exact.solve(om), enum_float.solve(om)
                for q in om["queries"]:
                    self.assertLessEqual(max(abs(float(a) - b) for a, b in zip(oe["marg"][q], of["marg"][q])), 1e-12)

    def test_beta_moment(self):
        # E[t] for Beta(4,6) = 4/10; E[t^2] = 4*5/(10*11)
        from fractions import Fraction
        self.assertEqual(enum_exact.beta_moment(4, 6, 1, 0), Fraction(2, 5))
        self.assertEqual(enum_exact.beta_moment(4, 6, 2, 0), Fraction(20, 110))


if __name__ == "__main__":
    unittest.main()
