"""S1 exit checks for the C evaluator (kernel/joint/libjsg.so via jsg.py).

1. Random models: every seed in fixtures/random_oracles.jsonl, evaluated with
   the default plan (fan 12, degree cap 48) and with a stress plan (fan 2,
   degree cap 2: deep product trees, min-degree fallback); all marginals and
   pairs must agree with the exact oracle values to <= 1e-12, and log P(E)
   to <= 1e-12 relative.
2. Device family (if $JSG_DEVICE_DIR is set): device_M{M}.json for M in
   1,3,10,11,100,1000 against the rational cutset oracle (computed here) to
   <= 1e-12, and the oracle against expected.json to the printed digits.
   The device spec is kept outside the repository (order: no note-derived
   content in the repo).
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jsg
from fixtures import randmodels

HERE = os.path.dirname(os.path.abspath(__file__))


def flat(res, model):
    out = []
    for q in model["queries"]:
        out += list(res["marg"][q])
    return out + list(res["pairs"])


def check_random():
    recs = [json.loads(l) for l in open(os.path.join(HERE, "fixtures", "random_oracles.jsonl"))]
    worst, worst_lz, nfail = 0.0, 0.0, 0
    for r in recs:
        m = randmodels.generate(r["seed"])["model"]
        for fan, cap in ((0, 0), (2, 2)):
            res = jsg.evaluate(m, fan, cap)
            if res.get("impossible"):
                nfail += 1; print("seed %d fan %d: impossible" % (r["seed"], fan)); continue
            d = max(abs(a - b) for a, b in zip(flat(res, m), r["values"]))
            dl = abs(res["logz"] - r["logz"]) / max(1.0, abs(r["logz"]))
            worst, worst_lz = max(worst, d), max(worst_lz, dl)
            if d > 1e-12 or dl > 1e-12:
                nfail += 1; print("FAIL seed %d fan %d: d=%.3e dlogz=%.3e" % (r["seed"], fan, d, dl))
    print("RANDOM models=%d plans=%d worst_abs=%.3e worst_logz_rel=%.3e fails=%d -> %s" % (
        len(recs), 2 * len(recs), worst, worst_lz, nfail, "PASS" if nfail == 0 else "FAIL"), flush=True)
    return nfail == 0


def check_device(ddir):
    from oracles import cutset_exact
    exp = json.load(open(os.path.join(ddir, "expected.json")))
    ok = True
    for M in (1, 3, 10, 11, 100, 1000):
        m = json.load(open(os.path.join(ddir, "device_M%d.json" % M)))
        o = cutset_exact.solve(m)
        p = jsg.Plan(m); res = p.run([v for _, v in m["evidence"]]); st = p.stats(); p.close()
        fo, fr = flat(o, m), flat(res, m)
        d = max(abs(float(a) - b) for a, b in zip(fo, fr))
        dl = abs(res["logz"] - o["logz"])
        e = exp[str(M)]
        names = {"H": float(o["marg"][0][1]), "R": float(o["marg"][1][1]), "X1": float(o["marg"][2][1])}
        if o["pairs"]:
            names["pair"] = float(o["pairs"][0])
        # agreement with the printed digits: round the exact value to as many
        # significant digits as the printed value has
        def sig(v):
            mant = repr(v).lower().split("e")[0].replace("-", "").replace(".", "").lstrip("0")
            return max(1, len(mant))
        dig = all(float("%.*e" % (sig(v) - 1, names[k])) == v for k, v in e.items())
        good = d <= 1e-12 and dig
        ok = ok and good
        print("DEVICE M=%d hidden=%d ops=%d work=%d maxclique=%d max|JT-rational|=%.3e |dlogP(E)|=%.3e printed_digits=%s -> %s" % (
            M, st["nhidden"], st["nops"], st["work_units"], st["max_clique_vars"], d, dl, dig, "PASS" if good else "FAIL"), flush=True)
    return ok


if __name__ == "__main__":
    ok = check_random()
    dd = os.environ.get("JSG_DEVICE_DIR")
    if dd:
        ok = check_device(dd) and ok
    else:
        print("DEVICE skipped (set JSG_DEVICE_DIR to the private device spec directory)")
    print("S1 CHECK -> %s" % ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)
