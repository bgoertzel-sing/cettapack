"""S5 fixes: the case index is sound under in-place edits (review finding 1 of
jsg-s5-s6), observe() indexes facts on arrival, and the block-regex tokenizer
builds the same index as the per-line split."""
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import pln  # noqa: E402
from fixtures import randpln  # noqa: E402


def _flip(line):
    if "(STV 1 1)" in line:
        return line.replace("(STV 1 1)", "(STV 0 1)")
    if "(STV 0 1)" in line:
        return line.replace("(STV 0 1)", "(STV 1 1)")
    return None


def inplace_probe(nmodels=200, seed0=0, mode="ask"):
    """The reviewer's probe: ask, then replace one fact line in place
    (facts[i] = ...), ask again on the same kernel and the same list object,
    and compare with a fresh kernel.  mode "observe": the same through
    observe(case, facts) + ask(None, ...).  Returns (applicable, stale, examples)."""
    applicable, stale, ex = 0, 0, []
    for s in range(seed0, seed0 + nmodels):
        g = randpln.generate(s)
        rng = random.Random(10_000 + s)
        k = pln.Kernel(); k.add_rules(g["rules"]); k.tell(g["told"])
        f = list(g["case_facts"])
        idx = [i for i, x in enumerate(f) if _flip(x)]
        if not idx:
            k.close(); continue
        applicable += 1
        def ask(kern, facts):
            if mode == "observe":
                kern.observe(g["case"], facts)
                return kern.ask(None, g["queries"], case=g["case"])
            return kern.ask(facts, g["queries"], case=g["case"])
        ask(k, f)
        i = rng.choice(idx)
        f[i] = _flip(f[i])                                  # in place: same list, same length
        if rng.random() < 0.5 and len(f) > 1:              # sometimes also the last line, to its own text
            f[-1] = str(f[-1])
        got = ask(k, f)
        fresh = pln.Kernel(); fresh.add_rules(g["rules"]); fresh.tell(g["told"])
        want = fresh.ask(list(f), g["queries"], case=g["case"])
        fresh.close(); k.close()
        if got != want:
            stale += 1
            if len(ex) < 5:
                ex.append((s, i, got, want))
    return applicable, stale, ex


def index_view(ix):
    return (ix.n, sorted(ix.ids), {c: list(v) for c, v in ix.lines.items()}, {c: list(v) for c, v in ix.items.items()},
            list(ix.other), dict(ix.sig), bool(ix.bad))  # which verdicts are settled depends on set order (settling stops at the first bad); whether one is bad does not


class TestInPlaceEdits(unittest.TestCase):
    def test_probe_ask_200(self):
        app, stale, ex = inplace_probe(200, 0, "ask")
        self.assertGreaterEqual(app, 100)
        self.assertEqual(stale, 0, ex)

    def test_probe_observe_200(self):
        app, stale, ex = inplace_probe(200, 0, "observe")
        self.assertEqual(stale, 0, ex)

    def test_removal_and_reorder_rebuild(self):
        g = randpln.generate(7)
        k = pln.Kernel(); k.add_rules(g["rules"]); k.tell(g["told"])
        f = list(g["case_facts"])
        k.ask(f, g["queries"]); k.ask(list(f), g["queries"])
        self.assertEqual((k.n["index_builds"], k.n["index_hits"]), (1, 1))  # an equal copy is a hit
        f.reverse(); k.ask(f, g["queries"])
        self.assertEqual(k.n["index_builds"], 2 if len(f) > 1 else 1)
        del f[0]; k.ask(f, g["queries"])
        self.assertEqual(k.n["index_builds"], 3 if len(f) > 0 else 2)


class TestObserve(unittest.TestCase):
    def test_observe_then_ask_none_equals_ask(self):
        for s in range(60):
            g = randpln.generate(s)
            a = pln.Kernel(); a.add_rules(g["rules"]); a.tell(g["told"])
            b = pln.Kernel(); b.add_rules(g["rules"]); b.tell(g["told"])
            b.observe(g["case"], g["case_facts"])
            self.assertEqual(b.ask(None, g["queries"], case=g["case"]), a.ask(g["case_facts"], g["queries"], case=g["case"]))
            a.close(); b.close()

    def test_ask_none_unobserved_raises(self):
        g = randpln.generate(3)
        k = pln.Kernel(); k.add_rules(g["rules"])
        with self.assertRaises(KeyError):
            k.ask(None, g["queries"], case=g["case"])

    def test_observe_survives_rule_change(self):
        g = randpln.generate(11)
        k = pln.Kernel(); k.add_rules(g["rules"]); k.observe(g["case"], g["case_facts"])
        k.tell(g["told"])                                   # new evidence for the rates
        fresh = pln.Kernel(); fresh.add_rules(g["rules"]); fresh.tell(g["told"])
        self.assertEqual(k.ask(None, g["queries"], case=g["case"]), fresh.ask(g["case_facts"], g["queries"], case=g["case"]))


class TestBlockTokenizer(unittest.TestCase):
    def test_regex_index_equals_split_index(self):
        odd = ["(: odd-1 (Node a0 c)  (STV 1 1))", "(: odd-3 (Node (a2) c) (STV 1 1))",
               "(: odd-4\n(Node a3 c) (STV 1 1))", "", "(Node a4 c)"]
        for s in range(80):
            g = randpln.generate(s)
            rng = random.Random(s)
            f = list(g["told"][:rng.randint(0, 40)]) + list(g["case_facts"])
            f += [x.replace(" c)", " %s)" % g["case"]) for x in rng.sample(odd, rng.randint(0, 3))]
            f += f[:rng.randint(0, 3)]                       # repeated report ids (C4)
            rng.shuffle(f)
            views = []
            for regex in (True, False):
                k = pln.Kernel(); k.add_rules(g["rules"])
                if not regex:
                    k._flat_tokens = lambda facts, start: None
                cut = rng.randint(0, len(f))
                k.observe(g["case"], f[:cut]); k.observe(g["case"], f)   # build, then append
                views.append(index_view(k.cidx[g["case"]]))
                k.close()
            self.assertEqual(views[0], views[1], s)


if __name__ == "__main__":
    unittest.main()
