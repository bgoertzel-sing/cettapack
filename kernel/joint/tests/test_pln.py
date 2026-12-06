"""Unit tests for the S2 compiler (pln.py): python3 -m unittest discover -s tests -t ."""
import os, sys, unittest
from fractions import Fraction

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import pln  # noqa: E402
from fixtures import randpln  # noqa: E402
from oracles import pln_enum  # noqa: E402

LINK = "(: l-{c} (Implication {a} (N {c} $t)) (CTV (STV {s1} {c1}) (STV {s0} {c0})))"


def link(a, c, s1=0.8, s0=0.1, c1=1, c0=1):
    return LINK.format(a=a, c=c, s1=s1, s0=s0, c1=c1, c0=c0)


def told(atoms, ncase=10):
    out = []
    for h in range(ncase):
        for i, x in enumerate(atoms):
            out.append("(: n-%s-h%d (N %s h%d) (STV %d 1))" % (x, h, x, h, (h + i) % 3 == 0))
    return out


def fact(x, v, case="t1", fid=None):
    return "(: %s (N %s %s) (STV %s 1))" % (fid or "n-%s-%s" % (x, case), x, case, v)


class TestCompiler(unittest.TestCase):
    def kernel(self, rules, roots):
        k = pln.Kernel(); k.add_rules(rules); k.tell(told(roots)); return k

    def against_oracle(self, rules, roots, facts, qs):
        k = self.kernel(rules, roots)
        a = k.ask(facts, ["(N %s t1)" % q for q in qs])
        o = pln_enum.posterior(rules, told(roots), facts, [("N", q, "t1") for q in qs], "t1")
        for q in qs:
            self.assertEqual(a[("N", q, "t1")][0], "point")
            self.assertAlmostEqual(a[("N", q, "t1")][1], float(o[("N", q, "t1")]), delta=1e-13)
        k.close()
        return a

    def test_alias_not_and_nested(self):
        rules = [link("(N a $t)", "b"), link("(N b $t)", "c", 1, 0), link("(N c $t)", "d", 0, 1),
                 link("(Or (N a $t) (And (N d $t) (Not (N x $t))))", "e", 0.9, 0.2)]
        self.against_oracle(rules, ["a", "x"], [fact("e", 1)], ["a", "b", "c", "d", "x"])

    def test_wide_or_split(self):
        ps = ["p%d" % i for i in range(9)]
        rules = [link("(Or %s)" % " ".join("(N %s $t)" % p for p in ps), "e", 1, 0)]
        k = self.kernel(rules, ps)
        self.against_oracle(rules, ps, [fact("e", 1), fact("p3", 0)], ["p0", "p8"])

    def test_nested_equals_flat(self):
        flat = [link("(Or (N a $t) (N b $t) (N c $t) (N d $t))", "e", 0.95, 0.05)]
        nest = [link("(Or (N a $t) (Or (N b $t) (Or (N c $t) (N d $t))))", "e", 0.95, 0.05)]
        r = [self.kernel(x, list("abcd")).ask([fact("e", 1), fact("b", 0)], ["(N a t1)", "(N c t1)"]) for x in (flat, nest)]
        for q in r[0]:
            self.assertLessEqual(abs(r[0][q][1] - r[1][q][1]), 1e-15)

    def test_multi_producer_declines(self):
        rules = [link("(N a $t)", "e"), link("(N b $t)", "e"), link("(N x $t)", "y")]
        a = self.kernel(rules, ["a", "b", "x"]).ask([fact("e", 1), fact("y", 1)], ["(N a t1)", "(N x t1)"])
        self.assertEqual(a[("N", "a", "t1")][:2], ("decline", "multi-producer"))
        self.assertEqual(a[("N", "x", "t1")][0], "point")   # another component is still answered

    def test_shared_owner_quadrature(self):
        # S3: one template rule with a confidence < 1 branch, grounded twice in
        # one graph, is one owner: a Gauss latent, equal to the exact-rational
        # owner oracle; under master's reading (local) it equals the mean
        from oracles import pln_owner_enum
        rules = ["(: r (Implication (N $x $t) (M $x $t)) (CTV (STV 0.8 0.02) (STV 0.1 1)))",
                 "(: o (Implication (And (M a $t) (M b $t)) (N e $t)) (CTV (STV 1 1) (STV 0 1)))"]
        for mode in ("shared", "local"):
            k = self.kernel(rules, ["a", "b"])
            k.stated_branch = mode
            a = k.ask([fact("e", 1)], ["(N a t1)"])
            ex = pln_owner_enum.posterior(rules, told(["a", "b"]), [fact("e", 1)], [("N", "a", "t1")], "t1", stated_branch=mode)
            self.assertEqual(a[("N", "a", "t1")][0], "point")
            self.assertLessEqual(abs(a[("N", "a", "t1")][1] - float(ex[("N", "a", "t1")])), 1e-15)
        # the cost rule: an owner needing more Gauss nodes than qmax is declined, tagged
        k = self.kernel(rules, ["a", "b"]); k.qmax = 1
        a = k.ask([fact("e", 1)], ["(N a t1)"])
        self.assertEqual(a[("N", "a", "t1")][:2], ("decline", "owner-degree"))
        # a point law (c = 1) is not an owner
        rules[0] = "(: r (Implication (N $x $t) (M $x $t)) (CTV (STV 0.8 1) (STV 0.1 1)))"
        a = self.kernel(rules, ["a", "b"]).ask([fact("e", 1)], ["(N a t1)"])
        self.assertEqual(a[("N", "a", "t1")][0], "point")

    def test_owner_joins_components(self):
        # evidence on b's chain moves the shared owner and so the answer about a:
        # the two otherwise separate components are joined through the owner
        rules = ["(: r (Implication (N $x $t) (M $x $t)) (CTV (STV 0.5 0.01) (STV 0.2 1)))"]
        k = self.kernel(rules, ["a", "b"])
        base = k.ask([], ["(M a t1)"])[("M", "a", "t1")][1]
        mb = "(: m-b-t1 (M b t1) (STV 1 1))"
        moved = self.kernel(rules, ["a", "b"]).ask([fact("b", 1), mb], ["(M a t1)"])
        self.assertGreater(moved[("M", "a", "t1")][1], base + 1e-3)

    def test_relevance_identical(self):
        # S3 template-level relevance: facts in query-free template components
        # are set aside; answers (and impossible evidence) equal the S2 path
        nimp = 0
        for seed in range(1, 151):
            g = randpln.generate(seed)
            out = []
            for rel in (True, False):
                k = pln.Kernel(relevance=rel); k.add_rules(g["rules"]); k.tell(g["told"])
                out.append(k.ask(g["case_facts"], g["queries"])); k.close()
            self.assertEqual(out[0], out[1])
            nimp += any(a[0] == "impossible" for a in out[0].values())
        # a certain link in a query-free component, contradicted: impossible both ways
        rules = [link("(N a $t)", "b", 1, 0), link("(N x $t)", "y")]
        for rel in (True, False):
            k = pln.Kernel(relevance=rel); k.add_rules(rules); k.tell(told(["a", "x"]))
            a = k.ask([fact("a", 1), fact("b", 0)], ["(N y t1)"])
            self.assertEqual(a[("N", "y", "t1")], ("impossible",))

    def test_relevance_keeps_answers_and_guard(self):
        # S3 lures speed-up: facts in a query-free template component are set
        # aside before parsing; the answer is unchanged and zero mass there is
        # still caught (certain Not link observed equal on both ends; alias
        # observed with two values; a plain conflict on one atom)
        rules = [link("(N a $t)", "b", 0.7, 0.2), link("(N x $t)", "y", 0, 1),
                 link("(N u $t)", "w", 1, 0), link("(N p $t)", "q", 0.9, 0.0)]
        cases = [([fact("b", 1)], "possible"),
                 ([fact("b", 1), fact("x", 1), fact("y", 1)], "impossible"),       # y = Not x
                 ([fact("b", 1), fact("u", 1), fact("w", 0)], "impossible"),       # w = u
                 ([fact("b", 1), fact("p", 0), fact("q", 1)], "impossible"),       # q needs p
                 ([fact("b", 1), fact("p", 1), fact("q", 1)], "possible"),
                 ([fact("b", 1), fact("x", 1), fact("x", 0, fid="other")], "impossible")]
        for rel in (True, False):
            k = pln.Kernel(relevance=rel); k.add_rules(rules); k.tell(told(list("axup")))
            for facts, want in cases * 2:                 # twice: the second pass hits the memo
                a = k.ask(facts, ["(N a t1)"])[("N", "a", "t1")]
                self.assertEqual(a[0], "point" if want == "possible" else "impossible", (rel, facts))
        on, off = pln.Kernel(), pln.Kernel(relevance=False)
        for k in (on, off):
            k.add_rules(rules); k.tell(told(list("axup")))
        for facts, _ in cases:
            self.assertEqual(repr(on.ask(facts, ["(N a t1)", "(N b t1)"])), repr(off.ask(facts, ["(N a t1)", "(N b t1)"])))
        self.assertGreater(on.n["facts_set_aside"], 0)

    def test_relevance_random_identical(self):
        for seed in range(1, 121):
            g = randpln.generate(seed)
            r = []
            for rel in (True, False):
                k = pln.Kernel(relevance=rel); k.add_rules(g["rules"]); k.tell(g["told"])
                r.append(repr(k.ask(g["case_facts"], g["queries"])))
            self.assertEqual(r[0], r[1], seed)

    def test_cycle_declines(self):
        rules = [link("(N a $t)", "b"), link("(N b $t)", "a")]
        a = self.kernel(rules, []).ask([], ["(N a t1)"])
        self.assertEqual(a[("N", "a", "t1")][:2], ("decline", "cycle"))

    def test_impossible_evidence(self):
        rules = [link("(N a $t)", "b", 1, 0), link("(N x $t)", "y")]
        k = self.kernel(rules, ["a", "x"])
        a = k.ask([fact("a", 1), fact("b", 0)], ["(N x t1)"])    # contradiction in a component with no query
        self.assertEqual(a[("N", "x", "t1")], ("impossible",))
        a = k.ask([fact("a", 1, "t2"), fact("b", 1, "t2")], ["(N x t2)"])
        self.assertEqual(a[("N", "x", "t2")][0], "point")

    def test_cache_reuse_matches_fresh(self):
        rules = [link("(N a $t)", "b"), link("(Or (N b $t) (N c $t))", "d", 0.9, 0.05)]
        k = self.kernel(rules, ["a", "c"])
        k.ask([fact("d", 1, "t1")], ["(N a t1)"])
        k.tell(["(: n-a-t1 (N a t1) (STV 1 1))", "(: n-c-t1 (N c t1) (STV 0 1))"])   # counts move
        got = k.ask([fact("d", 0, "t2")], ["(N a t2)"])[("N", "a", "t2")][1]
        self.assertEqual(k.n["front_hit"], 1)
        fresh = pln.Kernel(); fresh.add_rules(rules)
        fresh.tell(told(["a", "c"]) + ["(: n-a-t1 (N a t1) (STV 1 1))", "(: n-c-t1 (N c t1) (STV 0 1))"])
        self.assertAlmostEqual(got, fresh.ask([fact("d", 0, "t2")], ["(N a t2)"])[("N", "a", "t2")][1], delta=1e-15)

    def test_soft_fact_is_pearl_likelihood(self):
        rules = [link("(N a $t)", "b")]
        facts = ["(: rep1 (N b t1) (STV 0.7 0.5))", "(: rep1 (N b t1) (STV 0.7 0.5))"]   # one id, one factor
        self.against_oracle(rules, ["a"], facts, ["a"])

    def test_random_against_oracle(self):
        for seed in range(1, 40):
            g = randpln.generate(seed)
            k = pln.Kernel(); k.add_rules(g["rules"]); k.tell(g["told"])
            a = k.ask(g["case_facts"], g["queries"])
            o = pln_enum.posterior(g["rules"], g["told"], g["case_facts"], [pln.parse(q) for q in g["queries"]], g["case"])
            for q in g["queries"]:
                r = a[pln.parse(q)]
                if o is None:
                    self.assertEqual(r, ("impossible",), seed)
                else:
                    self.assertLessEqual(abs(r[1] - float(o[pln.parse(q)])), 1e-12, seed)
            k.close()


if __name__ == "__main__":
    unittest.main()
