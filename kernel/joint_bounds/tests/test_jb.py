"""Quick unit tests: python3 -m unittest discover -s tests -t ."""
import os
import sys
import unittest
from fractions import Fraction as F

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import jb  # noqa: E402
import recheck  # noqa: E402
import worldtable  # noqa: E402
from oracles import lp_exact, vertex_exact  # noqa: E402

A, B, ALL = 0b1010, 0b1100, 0b1111  # premises A (bit 0), B (bit 1) over 4 worlds


def net(cpt1, branches, evidence=None, query=None):
    return {"n": 2, "nodes": [{"parents": [], "cpt": [["f", 7, 10]]}, {"parents": [0], "cpt": cpt1}],
            "branches": branches, "evidence": evidence or {}, "queries": [query or {"1": 1}]}


class LP(unittest.TestCase):
    def solve(self, cons, ev, q):
        st, lay, res = jb.lp(4, cons, ev, [q])
        return st, recheck.certify(4, cons, ev, q, lay, res[0]), lp_exact.sharp(4, cons, ev, q)

    def test_frechet(self):
        cons = [(A, ALL, F(3, 4), F(3, 4)), (B, ALL, F(1, 2), F(1, 2))]
        st, (L, U, how), (oL, oU, _) = self.solve(cons, ALL, A & B)
        self.assertEqual((L, U, oL, oU), (F(1, 4), F(1, 2), F(1, 4), F(1, 2)))
        self.assertEqual(how, ["basis", "basis"])

    def test_conditional_query(self):
        cons = [(A, ALL, F(3, 4), F(3, 4)), (B, ALL, F(1, 2), F(1, 2))]
        _, (L, U, _), (oL, oU, _) = self.solve(cons, B, A)  # P(A | B)
        self.assertEqual((L, U), (F(1, 2), F(1)))
        self.assertEqual((oL, oU), (L, U))

    def test_infeasible(self):
        cons = [(A, ALL, F(1, 2), F(1, 2)), (B, ALL, F(9, 10), F(9, 10)), (A, B, F(1), F(1))]
        st, cert, orc = self.solve(cons, ALL, A)
        self.assertEqual(st, 1)
        self.assertIsNone(cert)
        self.assertIsNone(orc)

    def test_bad_basis_falls_back(self):
        cons = [(A, ALL, F(3, 4), F(3, 4)), (B, ALL, F(1, 2), F(1, 2))]
        st, lay, res = jb.lp(4, cons, ALL, [A & B])
        res[0]["basis_lo"] = [0, 1, 2]  # not optimal / not feasible
        L, U, how = recheck.certify(4, cons, ALL, A & B, lay, res[0])
        self.assertEqual((L, U), (F(1, 4), F(1, 2)))
        self.assertEqual(how[0], "fallback")
        (clo, chi), codes = jb.certify(4, cons, ALL, A & B, lay, res[0])
        self.assertEqual(codes[0], 1)  # C re-check rejects it too
        self.assertIsNone(clo)
        self.assertEqual(codes[1], 0)
        self.assertTrue(F(chi) >= F(1, 2) and chi - 0.5 < 1e-15)

    def test_c_certify_outward(self):
        cons = [(A, ALL, F(1, 3), F(1, 3)), (B, ALL, F(2, 3), F(2, 3))]
        st, lay, res = jb.lp(4, cons, ALL, [A & B])
        (clo, chi), codes = jb.certify(4, cons, ALL, A & B, lay, res[0])
        self.assertEqual(codes, (0, 0))
        self.assertTrue(F(clo) <= 0 <= F(clo) + F(1, 10**15))
        self.assertTrue(F(1, 3) <= F(chi) < F(1, 3) + F(1, 10**15))


class Vertex(unittest.TestCase):
    def test_one_branch(self):
        spec = net([["b", 0], ["f", 3, 10]], [[[0, 1], [1, 1]]])
        st, res = worldtable.run(spec, jb)
        ex = vertex_exact.bounds(spec)["exact"][0]
        self.assertEqual(ex, [F(21, 100), F(51, 100)])
        self.assertTrue(F(res[0]["lo"]) <= ex[0] and F(res[0]["hi"]) >= ex[1])
        self.assertLess(res[0]["hi"] - res[0]["lo"] - 0.3, 1e-12)

    def test_zero_evidence_vertex_skipped(self):
        # P(node0 | node1 = 1) with P(node1 = 1 | node0 = 0) = t0 in [0, 1], P(node1 = 1 | node0 = 1) = t1 in [0, 1]:
        # D = 0.7 t1 + 0.3 t0 vanishes at the vertex (0, 0) only.
        spec = net([["b", 0], ["b", 1]], [[[0, 1], [1, 1]], [[0, 1], [1, 1]]], {"1": 1}, {"0": 1})
        st, res = worldtable.run(spec, jb)
        b = vertex_exact.bounds(spec)
        self.assertEqual(st, 0)
        self.assertTrue(b["zero_vertices"])
        self.assertEqual(b["exact"][0], [F(0), F(1)])
        self.assertEqual((res[0]["lo"], res[0]["hi"]), (0.0, 1.0))

    def test_impossible_evidence(self):
        spec = net([["b", 0], ["f", 0, 1]], [[[0, 1], [0, 1]]], {"1": 1}, {"0": 1})
        st, _ = worldtable.run(spec, jb)
        self.assertEqual(st, 2)
        self.assertEqual(vertex_exact.bounds(spec)["status"], "evidence-zero")

    def test_shared_branch_refused(self):
        # one branch t as both P(node1 | node0 = 0) and P(node1 | node0 = 1) is fine (each world has one);
        # a branch entering one world twice is not multilinear: P = t (1 - t) peaks inside, at t = 1/2.
        spec = {"n": 2, "nodes": [{"parents": [], "cpt": [["b", 0]]}, {"parents": [], "cpt": [["b", 0]]}],
                "branches": [[[0, 1], [1, 1]]], "evidence": {}, "queries": [{"0": 1, "1": 0}]}
        with self.assertRaises(ValueError):
            worldtable.build(spec)
        mid = vertex_exact._point(spec, [F(1, 2)])
        ends = [vertex_exact._point(spec, [F(t)])[0][0] for t in (0, 1)]
        self.assertEqual(mid[0][0], F(1, 4))
        self.assertEqual(ends, [0, 0])


if __name__ == "__main__":
    unittest.main()
