"""S2 exit checks for the PLN -> factor compiler (pln.py) and the suite adapter.

1. RANDOM: seeded random PLN statement sets (fixtures/randpln.py: links,
   certain aliases and Nots, constants, confidence < 1 branches, And/Or/Not
   nested to depth 2, wide Ors, soft facts, labelled cases for the roots'
   counts) against oracles/pln_enum.py, an exact-rational enumeration over the
   case's atoms that shares no code with the compiler; <= 1e-12, and impossible
   evidence flagged by both.
2. NESTED: the same random sets stated with nested binary compounds equal the
   flat statements to <= 1e-15.
3. SUITE-NESTED ($CGB_SRC): the suite's own game loop (probes.game.run_game,
   20 rounds) run twice through the adapter, flat and --compounds nested;
   every belief must agree to <= 1e-15.
Acceptance 1 (learned_error and coverage on every family) is measured by the
suite's CLI through jsg_backend.py (see REPORT.md, run_suite.sh).
"""
import os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pln  # noqa: E402
from fixtures import randpln  # noqa: E402
from oracles import pln_enum  # noqa: E402


def check_random(seeds):
    worst = worst_n = 0.0
    nq = nimp = fail = ncase_nested = 0
    for seed in seeds:
        g = randpln.generate(seed)
        k = pln.Kernel(); k.add_rules(g["rules"]); k.tell(g["told"])
        a = k.ask(g["case_facts"], g["queries"]); k.close()
        qs = [pln.parse(q) for q in g["queries"]]
        o = pln_enum.posterior(g["rules"], g["told"], g["case_facts"], qs, g["case"])
        for q in qs:
            if o is None:
                nimp += 1
                if a[q] != ("impossible",):
                    fail += 1; print("FAIL random seed %d %s: oracle impossible, kernel %r" % (seed, pln.show(q), a[q]))
                continue
            if a[q][0] != "point":
                fail += 1; print("FAIL random seed %d %s: %r" % (seed, pln.show(q), a[q])); continue
            d = abs(a[q][1] - float(o[q])); worst = max(worst, d); nq += 1
            if d > 1e-12:
                fail += 1; print("FAIL random seed %d %s: %r vs %r" % (seed, pln.show(q), a[q][1], float(o[q])))
        gn = randpln.generate(seed, nested=True)
        if gn["rules"] != g["rules"]:
            ncase_nested += 1
            kn = pln.Kernel(); kn.add_rules(gn["rules"]); kn.tell(gn["told"])
            an = kn.ask(gn["case_facts"], gn["queries"]); kn.close()
            for q in qs:
                if (a[q][0] == "point") != (an[q][0] == "point"):
                    fail += 1; print("FAIL nested seed %d: %r vs %r" % (seed, a[q], an[q])); continue
                if a[q][0] == "point":
                    dn = abs(a[q][1] - an[q][1]); worst_n = max(worst_n, dn)
                    if dn > 1e-15:
                        fail += 1; print("FAIL nested seed %d %s: %.3e" % (seed, pln.show(q), dn))
    print("RANDOM seeds=%d queries=%d impossible=%d worst|kernel-rational|=%.3e -> %s" % (
        len(seeds), nq, nimp, worst, "PASS" if worst <= 1e-12 else "FAIL"))
    print("NESTED seeds with nested compounds=%d worst|nested-flat|=%.3e -> %s" % (
        ncase_nested, worst_n, "PASS" if worst_n <= 1e-15 else "FAIL"))
    return fail == 0


def check_suite_nested():
    src = os.environ["CGB_SRC"]
    if src not in sys.path:
        sys.path.insert(0, src)
    from probes import statements
    from probes.game import GameConfig, run_game
    from jsg_backend import JointKernel

    class Rec(JointKernel):
        def __init__(self):
            JointKernel.__init__(self); self.seen = {}

        def beliefs(self, observation, keys, budget):
            b = JointKernel.beliefs(self, observation, keys, budget); self.seen.update(b); return b
    ok = True
    for fam, sizes in (("explaining-away", ("pair", "s", "m", "l")), ("interventions", ("s", "m", "l")), ("treewidth", ("w3", "w6"))):
        for size in sizes:
            for seed in (1, 2):
                res = []
                for st in (statements, statements.nested):
                    b = Rec(); b.statements = st
                    run_game(GameConfig(fam, size, seed, 200, 20, None, 16.0), b); b.close()
                    res.append(b.seen)
                keys = set(res[0]) | set(res[1])
                miss = len(keys) - len(set(res[0]) & set(res[1]))
                d = max(abs(res[0][k] - res[1][k]) for k in keys if k in res[0] and k in res[1])
                good = d <= 1e-15 and miss == 0
                ok = ok and good
                print("SUITE-NESTED %s %s seed %d keys=%d max|nested-flat|=%.3e missing=%d -> %s" % (
                    fam, size, seed, len(keys), d, miss, "PASS" if good else "FAIL"), flush=True)
    return ok


if __name__ == "__main__":
    t0 = time.time()
    n = int(os.environ.get("S2_SEEDS", "500"))
    ok = check_random(range(1, n + 1))
    if os.environ.get("CGB_SRC"):
        ok = check_suite_nested() and ok
    else:
        print("SUITE-NESTED skipped (set CGB_SRC to ChainerGame-benchmarks/src)")
    print("S2 CHECK -> %s (%.1f s)" % ("PASS" if ok else "FAIL", time.time() - t0))
    sys.exit(0 if ok else 1)
