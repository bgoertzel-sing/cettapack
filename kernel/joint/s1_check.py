"""S1 exit checks for the C evaluator (kernel/joint/libjsg.so via jsg.py).

1. Random models: every seed in fixtures/random_oracles.jsonl, evaluated with
   the default plan (fan 12, degree cap 48) and with a stress plan (fan 2,
   degree cap 2: deep product trees, min-degree fallback); all marginals and
   pairs must agree with the exact oracle values to <= 1e-12, and log P(E)
   to <= 1e-12 relative.
2. Device family: device_M{M} for M in 1,3,10,11,100,1000 against the
   rational cutset oracle (computed here) to <= 1e-12, and the oracle against
   the expected values to the printed digits.  The models come from the
   committed generator fixtures/device_gen.py (S2), or from device_M{M}.json
   and expected.json in $JSG_DEVICE_DIR when that is set.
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


def _device(ddir, M):
    if ddir:
        return json.load(open(os.path.join(ddir, "device_M%d.json" % M)))
    from fixtures import device_gen
    return device_gen.device(M)


def check_device(ddir):
    from oracles import cutset_exact
    from fixtures import device_gen
    exp = json.load(open(os.path.join(ddir, "expected.json"))) if ddir else device_gen.expected()
    ok = True
    print("DEVICE models from %s" % (ddir or "fixtures/device_gen.py"))
    for M in (1, 3, 10, 11, 100, 1000):
        m = _device(ddir, M)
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


def check_incremental(nseq=3, nedit=6):
    """Value edits: random observation flips and factor-table edits on the
    random models; after each edit run_dirty must equal a fresh plan to <= 1e-12."""
    import random
    worst, nfail, nops_d, nops_t = 0.0, 0, 0, 0
    for seed in randmodels.SEEDS:
        m = randmodels.generate(seed)["model"]
        rng = random.Random(seed * 7 + 1)
        for _ in range(nseq):
            p = jsg.Plan(m); ev = [x for _, x in m["evidence"]]; p.run(ev)
            facs = [dict(f) for f in m["factors"]]
            for _ in range(nedit):
                if rng.random() < 0.6 and ev:
                    i = rng.randrange(len(ev)); ev[i] = 1 - ev[i]; p.set_obs(i, ev[i])
                else:
                    fi = rng.randrange(len(facs)); t = [rng.randint(1, 19) / 20.0 for _ in facs[fi]["table"]]
                    facs[fi] = dict(facs[fi], table=t); p.set_factor(fi, t)
                r = p.run_dirty()
                m2 = dict(m, factors=facs, evidence=[[v, x] for (v, _), x in zip(m["evidence"], ev)])
                f = jsg.evaluate(m2)
                nops_d += r.get("ndirty", 0); nops_t += p.stats()["nops"]
                if r.get("impossible") or f.get("impossible"):
                    if bool(r.get("impossible")) != bool(f.get("impossible")):
                        nfail += 1; print("FAIL incremental seed %d: impossible mismatch" % seed)
                    continue
                d = max(abs(a - b) for a, b in zip(flat(r, m), flat(f, m)))
                d = max(d, abs(r["logz"] - f["logz"]) / max(1.0, abs(f["logz"])))
                worst = max(worst, d)
                if d > 1e-12:
                    nfail += 1; print("FAIL incremental seed %d d=%.3e" % (seed, d))
            p.close()
    print("INCREMENTAL edits=%d worst=%.3e dirty_ops=%d of %d plan ops re-run (%.1f%%) fails=%d -> %s" % (
        len(randmodels.SEEDS) * nseq * nedit, worst, nops_d, nops_t, 100.0 * nops_d / max(1, nops_t), nfail, "PASS" if nfail == 0 else "FAIL"), flush=True)
    return nfail == 0


def check_logscale(ddir):
    """Fan-in cap off (fan 4096): the device collect product then underflows in
    linear scale and the op falls back to log scale; answers must not change."""
    from oracles import cutset_exact
    ok = True
    for M in (100, 1000):
        m = _device(ddir, M)
        o = cutset_exact.solve(m)
        r = jsg.evaluate(m, 4096, 0)
        d = max(abs(float(a) - b) for a, b in zip(flat(o, m), flat(r, m))) if not r.get("impossible") else float("inf")
        ok = ok and d <= 1e-12
        print("LOGSCALE device M=%d fan=4096 max|JT-rational|=%.3e -> %s" % (M, d, "PASS" if d <= 1e-12 else "FAIL"), flush=True)
    return ok


def check_suite():
    """Optional ($CGB_SRC): suite rounds converted by oracles/suite_bridge.py,
    evaluator vs the suite's own exact posterior (World.posterior), and the
    speed models' text files written to $JSG_BENCH_DIR if set."""
    from oracles import suite_bridge
    ok, bd = True, os.environ.get("JSG_BENCH_DIR")
    for fam, sizes in (("explaining_away", ("s", "m", "l")), ("treewidth", ("w3", "w6", "w10"))):
        for size in sizes:
            for seed in (1, 2):
                m, post = suite_bridge.instance(fam, size, seed)
                p = jsg.Plan(m); st = p.stats(); r = p.run([x for _, x in m["evidence"]]); p.close()
                d = max(abs(r["marg"][q][1] - x) for q, x in zip(m["queries"], post))
                good = d <= 1e-12; ok = ok and good
                print("SUITE %s %s seed %d hidden=%d maxclique=%d work=%d max|JT-suite|=%.3e -> %s" % (
                    fam, size, seed, st["nhidden"], st["max_clique_vars"], st["work_units"], d, "PASS" if good else "FAIL"), flush=True)
                if bd and size in ("l", "w10"):
                    jsg.to_text(m, os.path.join(bd, "%s_%s_s%d.txt" % (fam, size, seed)))
    return ok


if __name__ == "__main__":
    ok = check_random()
    ok = check_incremental() and ok
    if os.environ.get("CGB_SRC"):
        ok = check_suite() and ok
    else:
        print("SUITE skipped (set CGB_SRC to ChainerGame-benchmarks/src)")
    dd = os.environ.get("JSG_DEVICE_DIR")
    ok = check_device(dd) and ok
    ok = check_logscale(dd) and ok
    print("S1 CHECK -> %s" % ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)
