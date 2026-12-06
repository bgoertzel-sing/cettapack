"""Acceptance 3: per-query time. Writes the C bench input (text) for every
case in the given fixture files, and times the exact paths in Python:
the rational LP (oracles/lp_exact, both ends, with its certificate check),
the exact re-check of the C bases (recheck.certify), and the rational
vertex oracle. Usage: python3 bench.py OUTDIR FILE...  then
build/jb_bench OUTDIR/cases.txt (bench.sh does both)."""
import json
import os
import statistics
import sys
import time
from fractions import Fraction as F

import jb
import recheck
import worldtable
from oracles import lp_exact, vertex_exact


def thread_time():
    return time.thread_time()


def dump_lp(c):
    cons = c["constraints"]
    head = f"L {c['worlds']} {len(cons)} {c['evidence']:x} {len(c['queries'])} " + " ".join(f"{q:x}" for q in c["queries"])
    body = " ".join(f"{e:x} {cd:x} {float(F(*a))!r} {float(F(*b))!r} {F(*a).numerator} {F(*a).denominator} "
                    f"{F(*b).numerator} {F(*b).denominator}" for e, cd, a, b in cons)
    return head + " " + body


def dump_vertex(c):
    t = worldtable.build(c)
    K, W = t["K"], len(t["c"])
    parts = [f"V {K} {W} {len(t['qmasks'])}"]
    parts += [f"{float(a)!r} {float(b)!r} {float(1 - a)!r} {float(1 - b)!r}" for a, b in zip(t["lo"], t["hi"])]
    parts += [repr(float(x)) for x in t["c"]]
    if K:
        parts.append("".join(str(d) for row in t["code"] for d in row))
    parts.append("".join(map(str, t["emask"])))
    parts += ["".join(map(str, q)) for q in t["qmasks"]]
    return " ".join(parts)


def timed(fn, reps=1):
    t = thread_time()
    for _ in range(reps):
        r = fn()
    return r, (thread_time() - t) / reps


def main(outdir, paths):
    os.makedirs(outdir, exist_ok=True)
    rows = {"rational_lp": [], "recheck": [], "rational_vertex": []}
    per = open(os.path.join(outdir, "py_cases.jsonl"), "w")
    with open(os.path.join(outdir, "cases.txt"), "w") as f:
        for path in paths:
            for line in open(path):
                c = json.loads(line)
                if c["kind"] == "lp":
                    f.write(dump_lp(c) + "\n")
                    W, ev = c["worlds"], c["evidence"]
                    cons = [(e, cd, F(*a), F(*b)) for e, cd, a, b in c["constraints"]]
                    for q in c["queries"]:
                        _, t = timed(lambda: lp_exact.sharp(W, cons, ev, q))
                        rows["rational_lp"].append(t)
                    st, lay, res = jb.lp(W, cons, ev, c["queries"])
                    for q, r in zip(c["queries"], res):
                        _, t2 = timed(lambda: recheck.certify(W, cons, ev, q, lay, r))
                        rows["recheck"].append(t2)
                    per.write(json.dumps({"id": c["id"], "kind": "lp", "rational_lp_us": 1e6 * t, "py_recheck_us": 1e6 * t2,
                                          "worlds": W, "constraints": len(cons), "pivots": res[0]["pivots"]}) + "\n")
                else:
                    f.write(dump_vertex(c) + "\n")
                    _, t = timed(lambda: vertex_exact.bounds(c, interior=0))
                    rows["rational_vertex"].append(t / len(c["queries"]))
                    per.write(json.dumps({"id": c["id"], "kind": "vertex", "rational_vertex_us": 1e6 * t / len(c["queries"]),
                                          "worlds": 1 << c["n"], "K": len(c["branches"])}) + "\n")
    summary = {k: {"n": len(v), "median_us": round(1e6 * statistics.median(v), 1), "max_us": round(1e6 * max(v), 1)}
               for k, v in rows.items() if v}
    print(json.dumps(summary))
    json.dump(summary, open(os.path.join(outdir, "bench_py.json"), "w"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
