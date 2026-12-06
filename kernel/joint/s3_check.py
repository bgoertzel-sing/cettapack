"""S3 checks (writes to stdout; out/s3_check.log is its committed output).

FIXTURES   21 master graphs (fixtures/joint/master_sv): kernel (S, V, confidence)
           against master's recorded numbers (out/comparison.json); g10 and g21
           also with master's logged refined-rule laws (the order's instruction)
SHARED     shared_param cases (design section 1 table: the same laws and use
           counts; graphs rebuilt, see REPORT.md) against the exact-rational
           moments oracle (oracles/moments_exact.py) to 1e-12
RANDOM     the S0 owner-variant random models (fixtures/randmodels.py):
           S against enum_exact (all), moments and V against moments_exact
           (models with <= 12 hidden bits)
PLN        the compiler (pln.py) on 200 random statement sets with shared rule
           owners (fixtures/randpln_owners.py) against oracles/pln_owner_enum.py,
           C5 (shared) and master's reading (local); impossible evidence must agree;
           Kernel.stv (S, V, confidence) against the oracle's exact moments (60 sets)
MINIMAL    one Gauss node fewer than the rule gives must change the answer
"""
import json, math, os, signal, sys, time
from fractions import Fraction as F

_here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _here)
import owners, master_graph  # noqa: E402
from oracles import moments_exact, enum_exact  # noqa: E402
from fixtures import randmodels  # noqa: E402

FIX = os.path.join(_here, "..", "..", "fixtures", "joint", "master_sv")


def exact_answer(o, k=800):
    """Master's V and confidence from exact moments (rationals; sqrt in float)."""
    S = o["S"]; EZ2 = o["EZ"] ** 2
    rnn, rnz, rzz = o["ENN"] / EZ2, o["ENZ"] / EZ2, o["EZZ"] / EZ2
    Q = rnn - 2 * S * rnz + S * S * rzz
    vz = rzz - 1
    Sf = float(S)
    V = min(float(S * (1 - S)), float(Q) + max(Sf, 1 - Sf) * math.sqrt(float(vz * Q)))
    sp = min(max(Sf, 1e-6), 1 - 1e-6)
    n = sp * (1 - sp) / V - 1 if V > 0 else float("inf")
    conf = 1.0 if V <= 0 else (0.0 if n <= 0 else n / (n + k))
    return Sf, V, conf, (float(rnn), float(rnz), float(rzz))


def fixtures():
    comp = {g["graph"]: g for g in json.load(open(os.path.join(FIX, "out", "comparison.json")))["graphs"]}
    print("FIXTURES (master 33cca343, out/comparison.json): kernel vs master")
    print("%-24s %6s %18s %9s %9s %9s  %s" % ("graph", "shared", "master S", "dS", "dV", "dconf", "laws"))
    worst, nshared, nok = 0.0, 0, 0
    rows = []
    for name in sorted(comp):
        M = comp[name]
        g = master_graph.Graph(open(os.path.join(FIX, "graphs", name)).read())
        ov, laws = None, "derived"
        if name.startswith(("g10", "g21")):
            ov = {("rule", "sharedRule", int(b)): [float(F(l[1])), float(F(l[2]))] for b, l in M["master_rule_laws"].items()}
            laws = "master's logged rule laws"
            r0 = g.answer()
            print("%-24s %6s %18s %9.1e %9.1e %9.1e  %s" % (name[:-6], "", "", abs(r0["S"] - M["master_S"]),
                  abs(r0["V"] - M["master_V"]), abs(r0["confidence"] - M["master_node_stv"][1]), "derived (fold), for reference"))
        r = g.answer(law_override=ov)
        sh = max(r["uses"].values() or [0])
        nshared += sh > 1
        d = max(abs(r["S"] - M["master_S"]), abs(r["V"] - M["master_V"]), abs(r["confidence"] - M["master_node_stv"][1]))
        ok = d <= 1e-9
        nok += ok
        worst = max(worst, d)
        print("%-24s %6d %18.15f %9.1e %9.1e %9.1e  %s%s" % (name[:-6], sh, M["master_S"], abs(r["S"] - M["master_S"]),
              abs(r["V"] - M["master_V"]), abs(r["confidence"] - M["master_node_stv"][1]), laws, "" if ok else "  MISMATCH"))
        rows.append((name, r))
    print("FIXTURES -> %d/21 within 1e-9 (%d with a shared owner), worst %.1e: %s" % (nok, nshared, worst, "PASS" if nok == 21 else "FAIL"))
    return rows, nok == 21


def pop_model(k, law, mode="and", rule_law=None):
    """k members of one population owner (law), an observation rule over all
    members (point CPT), a report observed true; the query is member 0.
    rule_law: the k members are instead produced from k independent parent bits
    (population law) through one refined rule whose branch 1 is shared."""
    card, fac = [], []

    def new():
        card.append(2); return len(card) - 1
    owners_ = [law]
    mem = []
    for i in range(k):
        v = new()
        if rule_law is None:
            fac.append({"vars": [v], "table": ["1-t0", "t0"]})
        else:
            u = new()
            fac.append({"vars": [u], "table": ["1-t0", "t0"]})
            fac.append({"vars": [u, v], "table": ["4/5", "1/5", "1-t1", "t1"]})
        mem.append(v)
    if rule_law is not None:
        owners_.append(rule_law)
    c = new()
    tab = []
    for w in range(2 ** k):
        y = (w == 2 ** k - 1) if mode == "and" else (w != 0)
        tab += [0, 1] if y else [1, 0]
    fac.append({"vars": mem + [c], "table": tab})
    rep = new()
    fac.append({"vars": [c, rep], "table": ["9/10", "1/10", "1/5", "4/5"]})
    return {"card": card, "factors": fac, "owners": owners_, "evidence": [[rep, 1]], "queries": [mem[0]]}


SHARED_CASES = [("k=2, Beta(4,6)", pop_model(2, [4, 6])),
                ("k=5, Beta(4,6)", pop_model(5, [4, 6], "or")),
                ("k=8, Beta(2,2)", pop_model(8, [2, 2], "or")),
                ("k=10, Beta(31,71)", pop_model(10, [31, 71], "or")),
                ("k=6, population Beta(4,6) + rule branch Beta(9,2)", pop_model(6, [4, 6], "or", [9, 2]))]


def shared():
    print("\nSHARED (shared_param laws and use counts; exact rational oracle)")
    print("%-50s %5s %20s %9s %9s %9s %9s" % ("case", "uses", "oracle S", "dS", "dmoments", "dV", "dconf"))
    worst = 0.0
    for name, m in SHARED_CASES:
        q = m["queries"][0]
        o = moments_exact.solve(m, q)
        S, V, conf, rr = exact_answer(o)
        r = owners.evaluate_owner_model(m, q)
        dm = max(abs(a - b) for a, b in zip((r["r_nn"], r["r_nz"], r["r_zz"]), rr))
        d = max(abs(r["S"] - S), dm, abs(r["V"] - V), abs(r["confidence"] - conf))
        worst = max(worst, d)
        print("%-50s %5s %20.15f %9.1e %9.1e %9.1e %9.1e" % (name, owners.owner_uses(m), S, abs(r["S"] - S), dm,
                                                         abs(r["V"] - V), abs(r["confidence"] - conf)))
    print("SHARED -> worst %.1e: %s" % (worst, "PASS" if worst <= 1e-12 else "FAIL"))
    return worst <= 1e-12


def random_models():
    print("\nRANDOM (S0 owner-variant models, seeds 1001-1200)")
    w = {"S_vs_enum_exact": 0.0, "S": 0.0, "moments": 0.0, "V": 0.0, "conf": 0.0}
    n = nm = 0
    for seed in randmodels.SEEDS:
        m = randmodels.generate(seed).get("owner_variant")
        if not m:
            continue
        ex = enum_exact.solve(m)
        hid = len(m["card"]) - len(m["evidence"])
        for q in m["queries"]:
            r = owners.evaluate_owner_model(m, q)
            w["S_vs_enum_exact"] = max(w["S_vs_enum_exact"], abs(r["S"] - float(ex["marg"][q][1])))
            n += 1
            if hid > 12:
                continue
            S, V, conf, rr = exact_answer(moments_exact.solve(m, q))
            w["S"] = max(w["S"], abs(r["S"] - S))
            w["moments"] = max(w["moments"], max(abs(a - b) for a, b in zip((r["r_nn"], r["r_nz"], r["r_zz"]), rr)))
            w["V"] = max(w["V"], abs(r["V"] - V)); w["conf"] = max(w["conf"], abs(r["confidence"] - conf))
            nm += 1
    print("queries %d (S vs enum_exact), %d with moments (<= 12 hidden bits); worst: %s" %
          (n, nm, ", ".join("%s %.1e" % kv for kv in w.items())))
    ok = w["S_vs_enum_exact"] <= 1e-12 and w["S"] <= 1e-12 and w["moments"] <= 1e-12
    ok = ok and w["V"] <= 1e-12 and w["conf"] <= 1e-9
    print("RANDOM -> %s" % ("PASS" if ok else "FAIL"))
    return ok


def _alarm(*_):
    raise TimeoutError


def pln_sets():
    signal.signal(signal.SIGALRM, _alarm)
    import pln
    from fixtures import randpln_owners
    from oracles import pln_owner_enum
    print("\nPLN (pln.py vs oracles/pln_owner_enum.py, randpln_owners seeds 1-200)")
    ok, res = True, {}
    for mode in ("shared", "local"):
        worst, nq, nimp, nlat, maxn, bad = 0.0, 0, 0, 0, 0, 0
        for seed in range(1, 201):
            g = randpln_owners.generate(seed)
            qs = [pln.parse(q) for q in g["queries"]]
            k = pln.Kernel(stated_branch=mode); k.add_rules(g["rules"]); k.tell(g["told"])
            a = k.ask(g["case_facts"], qs)
            ex = pln_owner_enum.posterior(g["rules"], g["told"], g["case_facts"], qs, g["case"], stated_branch=mode)
            for q in qs:
                if ex is None:
                    nimp += 1; bad += a[q][0] != "impossible"; continue
                if a[q][0] != "point":
                    bad += 1; continue
                worst = max(worst, abs(a[q][1] - float(ex[q]))); nq += 1
            lat = [ln for s_ in k.plans.values() for ln in s_["text"].splitlines() if ln.startswith("latent:")]
            nlat += bool(lat)
            maxn = max([maxn] + [int(ln.rsplit("|", 1)[1]) for ln in lat])
            k.close()
        res[mode] = worst
        ok = ok and bad == 0 and worst <= 1e-12
        print("%-6s queries %d, impossible %d (agree), sets with latents %d, max nodes %d, mismatched kinds %d, worst %.1e" %
              (mode, nq, nimp, nlat, maxn, bad, worst))
    # confidence: Kernel.stv (every uncertain parameter an owner) against the
    # oracle's exact moments, both modes, scope "graph" (the oracle's graph)
    for mode in ("shared", "local"):
        w = {"S": 0.0, "V": 0.0, "conf": 0.0}; nq = 0; bad = 0; skipped = 0
        for seed in range(1, 61):
            g = randpln_owners.generate(seed)
            qs = [pln.parse(q) for q in g["queries"]]
            k = pln.Kernel(stated_branch=mode); k.add_rules(g["rules"]); k.tell(g["told"])
            a = k.stv(g["case_facts"], qs, scope="graph")
            signal.alarm(3)                       # the exact moment oracle is exponential: skip sets it cannot do in 3 s
            try:
                ex = pln_owner_enum.posterior(g["rules"], g["told"], g["case_facts"], qs, g["case"], stated_branch=mode, moments=True)
            except TimeoutError:
                skipped += 1; continue
            finally:
                signal.alarm(0)
            for q in qs:
                if ex is None:
                    bad += a[q][0] != "impossible"; continue
                if a[q][0] != "stv":
                    bad += 1; continue
                S, V, conf, _ = exact_answer(ex[q])
                w["S"] = max(w["S"], abs(a[q][1] - S)); w["V"] = max(w["V"], abs(a[q][2] - V))
                w["conf"] = max(w["conf"], abs(a[q][3] - conf)); nq += 1
            k.close()
        ok = ok and bad == 0 and w["S"] <= 1e-12 and w["V"] <= 1e-12 and w["conf"] <= 1e-9
        print("stv %-6s queries %d (sets skipped, oracle > 3 s: %d), mismatched kinds %d, worst S %.1e, V %.1e, confidence %.1e" %
              (mode, nq, skipped, bad, w["S"], w["V"], w["conf"]))
    print("PLN -> %s" % ("PASS" if ok else "FAIL"))
    return ok


def minimal():
    print("\nMINIMAL (one node fewer than the rule)")
    real = owners.nodes_for
    rows = [(n, owners.evaluate_owner_model(m, m["queries"][0])) for n, m in SHARED_CASES]
    owners.nodes_for = lambda u, mom=False: max(1, real(u, mom) - 1)
    try:
        for (name, m), (_, r) in zip(SHARED_CASES, rows):
            r1 = owners.evaluate_owner_model(m, m["queries"][0])
            print("%-50s dS %.1e  dV %.1e" % (name, abs(r1["S"] - r["S"]), abs(r1["V"] - r["V"])))
    finally:
        owners.nodes_for = real


if __name__ == "__main__":
    t0 = time.time()
    ok = fixtures()[1]
    ok = shared() and ok
    ok = random_models() and ok
    ok = pln_sets() and ok
    minimal()
    print("\nS3 CHECK -> %s (%.1fs)" % ("PASS" if ok else "FAIL", time.time() - t0))
