"""Writes fixtures/random_cases.jsonl: the 500 seeded cases with their rational
oracle answers (and, for marginal-only cases, the independence point).
Exact values are stored as [numerator, denominator]."""
import json
import sys
import time

from fixtures import randcases
from oracles import lp_exact, vertex_exact

pair = lambda q: [q.numerator, q.denominator]  # noqa: E731


def oracle(c):
    if c["kind"] == "lp":
        W, cons, ev, qs = randcases.lp_args(c)
        out = []
        for q in qs:
            s = lp_exact.sharp(W, cons, ev, q)
            if s is None:
                return {"status": "infeasible"}
            out.append([pair(s[0]), pair(s[1])])
        res = {"status": "ok", "exact": out, "certified": True}
        ip = randcases.independence_point(c)
        if ip is not None:
            lo, hi = s[0], s[1]
            res["independent"] = pair(ip)
            res["independent_unsound"] = lo != hi
            res["overcommit"] = lo < F_HALF < hi and ip != F_HALF
        return res
    b = vertex_exact.bounds(c)
    if b["status"] != "ok":
        return b
    return {"status": "ok", "exact": [[pair(lo), pair(hi)] for lo, hi in b["exact"]], "arg": b["arg"],
            "interior_ok": b["interior_ok"], "zero_vertices": b["zero_vertices"]}


from fractions import Fraction  # noqa: E402

F_HALF = Fraction(1, 2)

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "fixtures/random_cases.jsonl"
    t0 = time.time()
    with open(out, "w") as f:
        for seed in range(1, 501):
            c = randcases.case(seed)
            t = time.time()
            c["oracle"] = oracle(c)
            c["oracle_s"] = round(time.time() - t, 4)
            f.write(json.dumps(c) + "\n")
            f.flush()
            if seed % 50 == 0:
                print(seed, round(time.time() - t0, 1), flush=True)
    print("done", round(time.time() - t0, 1))
