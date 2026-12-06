"""Suite instances as constraint files, and the suite's own harness run on
the C primitive. Needs $CGB_SRC = zariuq/ChainerGame-benchmarks 75f1ca9 src/.

unknown-dependence: the problems each game draws (credal.run_game's own
sampling), as LP cases built from the problem's packet (worlds, P(event |
condition) bounds, query, evidence); "suite" = the sharp interval the suite
establishes from its exact certificates.

unidentified-stated: the real probes.game.run_game with a privileged backend.
For each unidentified query (a potential outcome of an unstudied treatment)
it writes the two-node network the statements give: Tendency (stated base
rate) -> potential outcome, whose stated rate is a fixed CPT entry and whose
unknown rate ((STV 0.5 0) in the statements) is a free branch in [0, 1];
"suite" = the suite's sharp interval for the key. Every answer goes back to
the harness as Bounded(point, lo, hi) from the C primitive.

Usage: python3 -m suite.extract OUT.jsonl SUMMARY.jsonl
"""
import json
import os
import random
import sys
from fractions import Fraction as F

sys.path.insert(0, os.environ["CGB_SRC"])
from probes import credal, game, unidentified_stated  # noqa: E402
from supplynet.game import Bounded  # noqa: E402

import jb  # noqa: E402
import recheck  # noqa: E402
import worldtable  # noqa: E402
from oracles import lp_exact, vertex_exact  # noqa: E402

pair = lambda q: [q.numerator, q.denominator]  # noqa: E731
SIZES = ("s", "m", "l")
SEEDS = (1, 2)
CASES = []


def mask(bits):
    return sum(1 << i for i, b in enumerate(bits) if b)


def credal_case(problem, tag):
    k = problem.packet()
    cons = [[mask(c["event"]), mask(c["condition"]), c["lower"], c["upper"]] for c in k["constraints"]]
    lo, hi = credal.sharp(problem)
    return {"id": tag, "kind": "lp", "sub": "suite-unknown-dependence", "worlds": k["worlds"], "constraints": cons,
            "evidence": mask(k["evidence"]), "queries": [mask(k["query"])],
            "suite": [[pair(lo), pair(hi)]], "independent_suite": problem.independent()}


def lp_answer(c):
    W = c["worlds"]
    cons = [(e, cd, F(*a), F(*b)) for e, cd, a, b in c["constraints"]]
    st, lay, res = jb.lp(W, cons, c["evidence"], c["queries"])
    L, U, how = recheck.certify(W, cons, c["evidence"], c["queries"][0], lay, res[0])
    # the recorded default: Bounded, with the independence point as the point
    n = W.bit_length() - 1
    ms = [F(*a) for _, _, a, _ in c["constraints"][:n]]
    num = den = F(0)
    for w in range(W):
        p = F(1)
        for i, m in enumerate(ms):
            p *= m if (w >> i) & 1 else 1 - m
        if (c["evidence"] >> w) & 1:
            den += p
            num += p * ((c["queries"][0] >> w) & 1)
    point = num / den
    return Bounded(float(point), recheck.down(L), recheck.up(U)), how


class CredalBackend:
    name = "jb-lp"

    def begin(self, problems, rates, history):
        self.problems = problems.by_name

    def beliefs(self, observation, keys, budget):
        out = {}
        for key in keys:
            p = self.problems[key[-1]]
            c = credal_case_public(p)
            out[key], _ = lp_answer(c)
        return out

    def resolve(self, period, observation):
        pass


def credal_case_public(problem):
    k = problem.packet()
    return {"worlds": k["worlds"], "evidence": mask(k["evidence"]), "queries": [mask(k["query"])],
            "constraints": [[mask(c["event"]), mask(c["condition"]), c["lower"], c["upper"]] for c in k["constraints"]]}


def stated_spec(world, predicate, subject):
    """Two-node network for a potential outcome: node 0 Tendency, node 1 the outcome."""
    x = "x" + subject[1:]
    var = {v.var: v for v in world.variables}
    unknown = dict(world.unknown)
    tend = var[("Tendency", x)]
    link = var[(predicate, subject)]
    dec = lambda v: F(str(v))  # noqa: E731  (the rates are two-decimal numbers)
    u = dec(tend.given)
    cpt = []
    for attr in ("without", "given"):  # configuration 0: Tendency false; 1: true
        if unknown.get((predicate, subject)) == attr:
            cpt.append(["b", 0])
        else:
            r = dec(getattr(link, attr))
            cpt.append(["f", r.numerator, r.denominator])
    return {"n": 2, "nodes": [{"parents": [], "cpt": [["f", u.numerator, u.denominator]]},
                              {"parents": [0], "cpt": cpt}],
            "branches": [[[0, 1], [1, 1]]], "evidence": {}, "queries": [{"1": 1}]}


class StatedBackend:
    name = "jb-vertex"
    privileged = True

    def __init__(self, tag):
        self.tag = tag

    def begin(self, world, timeline, history):
        self.world = world

    def beliefs(self, observation, keys, budget):
        evidence = {k[:2]: v for k, v in observation.seen.items()}
        queries = [k[:2] for k in keys]
        bounds = unidentified_stated.sharp(self.world, evidence, queries)
        exact = self.world.posterior(evidence, targets=queries)
        out = {}
        for key in keys:
            var = key[:2]
            if var in bounds:
                spec = stated_spec(self.world, *var)
                st, res = worldtable.run(spec, jb)
                r = res[0]
                out[key] = Bounded((r["lo"] + r["hi"]) / 2, r["lo"], r["hi"])
                lo, hi = bounds[var]
                CASES.append({"id": f"{self.tag}-{key[2]}-{var[0]}-{var[1]}", "kind": "vertex",
                              "sub": "suite-unidentified-stated", **spec, "suite_float": [[lo, hi]]})
            else:
                out[key] = exact[var]
        return out

    def resolve(self, period, observation):
        pass


def main(out_path, summary_path):
    summaries = []
    problems = credal.load()
    for size in SIZES:
        for seed in SEEDS:
            pool = [p for p in problems if p.size == size]
            chosen = random.Random(seed).sample(pool, min(20, len(pool)))
            for i, p in enumerate(chosen):
                CASES.append(credal_case(p, f"ud-{size}-s{seed}-p{i + 1}-{p.name}"))
            cfg = credal.GameConfig(size=size, seed=seed, rounds=20)
            summaries.append(credal.run_game(cfg, CredalBackend()))
    for size in SIZES:
        for seed in SEEDS:
            cfg = game.GameConfig(family="unidentified-stated", size=size, seed=seed)
            summaries.append(game.run_game(cfg, StatedBackend(f"us-{size}-s{seed}")))
    with open(out_path, "w") as f:
        for c in CASES:
            if c["kind"] == "lp":
                W, cons = c["worlds"], [(e, cd, F(*a), F(*b)) for e, cd, a, b in c["constraints"]]
                s = lp_exact.sharp(W, cons, c["evidence"], c["queries"][0])
                c["oracle"] = {"status": "ok", "exact": [[pair(s[0]), pair(s[1])]], "certified": True}
            else:
                b = vertex_exact.bounds(c)
                c["oracle"] = {"status": b["status"], "exact": [[pair(lo), pair(hi)] for lo, hi in b["exact"]]}
            f.write(json.dumps(c) + "\n")
    with open(summary_path, "w") as f:
        for s in summaries:
            f.write(json.dumps(s, default=str) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:3])
