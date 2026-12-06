"""S5 (cache / incremental) and S6 (router / budget) unit tests, plus the S4
route (bounds_route.py) on known answers."""
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import jsg  # noqa: E402
import pln  # noqa: E402
from fixtures import device_gen, randpln  # noqa: E402

CERTAIN = "(CTV (STV 1 1) (STV 0 1))"


def grid(w):
    idx = lambda i, j: i * w + j  # noqa: E731
    fs = [{"vars": [idx(i, j)], "table": [0.6, 0.4]} for i in range(w) for j in range(w)]
    for i in range(w):
        for j in range(w):
            if j + 1 < w:
                fs.append({"vars": [idx(i, j), idx(i, j + 1)], "table": [0.9, 0.1, 0.2, 0.8]})
            if i + 1 < w:
                fs.append({"vars": [idx(i, j), idx(i + 1, j)], "table": [0.9, 0.1, 0.2, 0.8]})
    return {"card": [2] * (w * w), "factors": fs, "evidence": [], "queries": [0], "pairs": []}


class TestBudget(unittest.TestCase):
    def test_grid_w20_declines_table(self):
        with self.assertRaises(jsg.BudgetError) as e:
            jsg.Plan(grid(20), budget=(pln.BUDGET_WORK, pln.BUDGET_TABLE))
        self.assertEqual(e.exception.kind, "budget-table")

    def test_work_budget(self):
        p = jsg.Plan(grid(6)); w = p.stats()["work_units"]; p.close()
        with self.assertRaises(jsg.BudgetError) as e:
            jsg.Plan(grid(6), budget=(w - 1, 0))
        self.assertEqual(e.exception.kind, "budget-work")
        jsg.Plan(grid(6), budget=(w, 0)).close()            # exactly at the budget: admitted

    def test_budget_is_reset_and_plans_unchanged(self):
        a = jsg.Plan(grid(5), budget=(pln.BUDGET_WORK, pln.BUDGET_TABLE))
        b = jsg.Plan(grid(5))
        self.assertEqual(a.stats(), b.stats())
        self.assertEqual(a.run([])["marg"], b.run([])["marg"])

    def test_kernel_declines_route_tagged(self):
        k = pln.Kernel(budget=(10, 1 << 22))                # a tiny work budget
        k.add_rules(["(: r1 (Implication (P a $t) (P b $t)) (CTV (STV 0.9 1) (STV 0.2 1)))"])
        a = k.ask([], ["(P b c1)"])[("P", "b", "c1")]
        self.assertEqual(a[:2], ("decline", "budget-work"))


class TestSlots(unittest.TestCase):
    def test_device_edit_dirty_ops_and_slot(self):
        m = device_gen.device(1000); m["pairs"] = []
        p = jsg.Plan(m)
        ev = [v for _, v in m["evidence"]]
        p.run(ev)
        ev[1000] = 1 - ev[1000]; p.set_obs(1000, ev[1000])
        out = p.run_dirty()
        self.assertEqual(out["ndirty"], 12)
        m["evidence"] = [[v, ev[i]] for i, (v, _) in enumerate(m["evidence"])]
        q = jsg.Plan(m); ref = q.run(ev)
        self.assertEqual(out["marg"], ref["marg"])
        self.assertIn(p.factor_slot(2 + 3 * 500 + 1)[0], ("arena", "view"))
        self.assertIsNone(p.factor_slot(10 ** 6))
        self.assertEqual(p.obs_slot(1000), 1)


class TestIncremental(unittest.TestCase):
    def test_random_edit_sequences(self):
        import s56_check
        self.assertTrue(s56_check.edit_sequences(40, seed0=500))

    def test_case_index_append_and_rebuild(self):
        g = randpln.generate(7)
        k = pln.Kernel(); k.add_rules(g["rules"]); k.tell(g["told"])
        f = list(g["case_facts"])
        k.ask(f, g["queries"]); k.ask(f, g["queries"])
        self.assertEqual(k.n["index_builds"], 1); self.assertEqual(k.n["index_hits"], 1)
        k.ask(f + ["(: extra-1 (Node a0 %s) (STV 1 1))" % g["case"]], g["queries"])
        self.assertEqual(k.n["index_appends"], 1)
        k.ask(f[1:], g["queries"])
        self.assertEqual(k.n["index_builds"], 2)


class TestBoundsRoute(unittest.TestCase):
    def credal(self, op, a, b):
        k = pln.Kernel()
        k.add_rules(["(: r (Implication (%s (A x p1) (B x p1)) (C x p1)) %s)" % (op, CERTAIN)])
        facts = ["(: pa (A x p1) (STV %s 1))" % a, "(: pb (B x p1) (STV %s 1))" % b]
        return k.ask(facts, ["(C x p1)"])[("C", "x", "p1")]

    def test_frechet_and_or(self):
        r = self.credal("And", 0.5, 0.7)
        self.assertEqual(r[0], "bounded")
        self.assertAlmostEqual(r[1], 0.35, places=12)        # the independence point
        self.assertAlmostEqual(r[2], 0.2, places=12); self.assertAlmostEqual(r[3], 0.5, places=12)
        r = self.credal("Or", 0.5, 0.7)
        self.assertAlmostEqual(r[2], 0.7, places=12); self.assertAlmostEqual(r[3], 1.0, places=12)

    def test_unknown_branch(self):
        k = pln.Kernel()
        k.add_rules(["(: r (Implication (T x $t) (Y y $t)) (CTV (STV 0.8 1) (STV 0.5 0)))"])
        k.tell(["(: t%d (T x h%d) (STV %d 1))" % (i, i, i < 3) for i in range(8)])   # 3 of 8 -> u = 4/10
        r = k.ask([], ["(Y y c1)"])[("Y", "y", "c1")]
        self.assertEqual(r[0], "bounded")
        u = 0.4
        self.assertAlmostEqual(r[2], u * 0.8, places=12); self.assertAlmostEqual(r[3], u * 0.8 + 1 - u, places=12)
        self.assertTrue(r[2] <= r[1] <= r[3])
        r = k.ask(["(: e (T x c2) (STV 1 1))"], ["(Y y c2)"])[("Y", "y", "c2")]   # identified: a point interval
        self.assertAlmostEqual(r[2], 0.8, places=12); self.assertAlmostEqual(r[3], 0.8, places=12)

    def test_no_route_without_trigger(self):
        k = pln.Kernel()
        k.add_rules(["(: r (Implication (T x $t) (Y y $t)) (CTV (STV 0.8 1) (STV 0.3 1)))"])
        self.assertEqual(k.ask([], ["(Y y c1)"])[("Y", "y", "c1")][0], "point")


if __name__ == "__main__":
    unittest.main()
