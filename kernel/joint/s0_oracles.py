"""S0 exit: on the 200 seeded random models the oracles agree to <= 1e-12.

For every seed: enum_float (flat float sum), enum_exact (exact integer sum,
E[N]/E[Z]) and cutset_exact (rational cutset conditioning) on the point model;
enum_float vs enum_exact on the owner variant.  Writes the oracle answers as
fixtures (floats correctly rounded from the exact Fractions, plus a sha256 of
the exact values) to fixtures/random_oracles.jsonl, and a summary line.
Usage: python3 s0_oracles.py [--out PATH] [--seeds a:b]
"""
import argparse, hashlib, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fixtures import randmodels
from oracles import enum_float, enum_exact, cutset_exact


def flat(res, model):
    out = []
    for q in model["queries"]:
        out += list(res["marg"][q])
    return out + list(res["pairs"])


def maxdiff(a, b):
    return max([abs(float(x) - float(y)) for x, y in zip(a, b)] or [0.0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "random_oracles.jsonl"))
    ap.add_argument("--seeds", default="")
    a = ap.parse_args()
    seeds = randmodels.SEEDS
    if a.seeds:
        lo, hi = map(int, a.seeds.split(":")); seeds = [s for s in seeds if lo <= s < hi]
    worst = {"float_vs_exact": 0.0, "cutset_vs_exact": 0.0, "owner_float_vs_exact": 0.0}
    n_own = 0; bad = []
    with open(a.out, "w") as fo:
        for s in seeds:
            t0 = time.time()
            g = randmodels.generate(s); m = g["model"]
            ex = enum_exact.solve(m); fl = enum_float.solve(m); cs = cutset_exact.solve(m)
            fe, ff, fc = flat(ex, m), flat(fl, m), flat(cs, m)
            d1, d2 = maxdiff(ff, fe), maxdiff(fc, fe)
            if fc != fe:   # exact vs exact must be identical Fractions
                bad.append((s, "cutset!=exact"))
            rec = {"seed": s, "hidden": len(m["queries"]), "values": [float(x) for x in fe],
                   "exact_sha256": hashlib.sha256(repr([str(x) for x in fe]).encode()).hexdigest()[:16],
                   "logz": ex["logz"], "d_float_exact": d1, "d_cutset_exact": d2, "cutset": cs["cutset"]}
            worst["float_vs_exact"] = max(worst["float_vs_exact"], d1)
            worst["cutset_vs_exact"] = max(worst["cutset_vs_exact"], d2)
            if "owner_variant" in g:
                om = g["owner_variant"]; n_own += 1
                oe, of = enum_exact.solve(om), enum_float.solve(om)
                d3 = maxdiff(flat(of, om), flat(oe, om))
                rec["owner_values"] = [float(x) for x in flat(oe, om)]
                rec["d_owner_float_exact"] = d3
                worst["owner_float_vs_exact"] = max(worst["owner_float_vs_exact"], d3)
            rec["sec"] = round(time.time() - t0, 3)
            fo.write(json.dumps(rec) + "\n"); fo.flush()
            print("seed %d h=%d d_float=%.2e d_cutset=%.2e%s %.1fs" % (s, rec["hidden"], d1, d2,
                  (" d_owner=%.2e" % rec["d_owner_float_exact"]) if "d_owner_float_exact" in rec else "", rec["sec"]), flush=True)
    ok = all(v <= 1e-12 for v in worst.values()) and not bad
    print("S0 SUMMARY models=%d owner_variants=%d worst=%s exact_identical=%s -> %s" % (
        len(seeds), n_own, json.dumps(worst), not bad, "PASS" if ok else "FAIL"), flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
