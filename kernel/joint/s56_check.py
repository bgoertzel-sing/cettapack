"""S5/S6 checks (t-2026-12-06-cettapack-jsg-s5-s6).

    python3 s56_check.py edits [N]     # N random edit sequences: incremental == full replan
    python3 s56_check.py grid          # S6: synthetic grids, w20 declines, decision time
    python3 s56_check.py device        # S5: device M=1000 edit cost (dirty ops) + slot map

edits: each sequence starts from a random PLN model (fixtures/randpln.py, seed
i) and applies 10 random edits to one long-lived kernel: observation flips and
soft-likelihood changes (value edits: dirty ops only), told labels (rate
edits: version slots), and added or dropped facts (structural edits: a new
shape key and a replan).  After every edit the long-lived kernel's answers are
compared with a fresh kernel that has seen the same rules and labels (a full
replan, incremental=False).  PASS when every answer has the same kind and
points differ by at most 1e-12.
"""
import os, random, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jsg  # noqa: E402
import pln  # noqa: E402
from fixtures import randpln  # noqa: E402

TOL = 1e-12


def _fact_parts(line):
    fid, atom, s, c = pln.parse_fact(line)
    return fid, atom, s, c


def edit_sequences(n, steps=10, seed0=1, modes=("copy",)):
    """modes (S5 fixes), one per sequence in turn: "copy" asks with a new list
    after every edit; "inplace" keeps ONE list object and edits it in place
    (held[:] = ...); "observe" does the same through observe(case, held) and
    ask(None, ...)."""
    worst, fails, kinds, nask, dirty, evals = 0.0, 0, {}, 0, 0, 0
    nmode = {}
    for seed in range(seed0, seed0 + n):
        mode = modes[(seed - seed0) % len(modes)]; nmode[mode] = nmode.get(mode, 0) + 1
        held = []
        g = randpln.generate(seed)
        rng = random.Random(1000 + seed)
        told = list(g["told"]); rng.shuffle(told)
        ntold = len(told) // 2
        inc = pln.Kernel(); inc.add_rules(g["rules"]); inc.tell(told[:ntold])
        facts = list(g["case_facts"]); case = g["case"]
        natoms = 1 + max(int(x) for l in g["rules"] for x in re.findall(r"\(Node a(\d+) ", l))
        for step in range(steps + 1):
            kind = "start"
            if step:
                kind = rng.choice(["flip", "flip", "soft", "tell", "add", "drop"])
                if kind == "flip" and facts:
                    i = rng.randrange(len(facts)); fid, atom, s, c = _fact_parts(facts[i])
                    if c >= 1.0 and s in (0.0, 1.0):
                        facts = facts[:i] + ["(: %s %s (STV %d 1))" % (fid, pln.show(atom), 1 - int(s))] + facts[i + 1:]
                    else:
                        kind = "soft"
                if kind == "soft":
                    soft = [i for i, l in enumerate(facts) if _fact_parts(l)[3] < 1.0]
                    if soft:
                        i = rng.choice(soft); fid, atom, s, c = _fact_parts(facts[i])
                        facts = facts[:i] + ["(: %s %s (STV %r 0.6))" % (fid, pln.show(atom), round(rng.uniform(0.05, 0.95), 6))] + facts[i + 1:]
                    else:
                        a = rng.randrange(natoms)
                        facts = facts + ["(: soft-e%d-%s (Node a%d %s) (STV %r 0.6))" % (step, case, a, case, round(rng.uniform(0.05, 0.95), 6))]
                if kind == "tell":
                    k = rng.randint(1, 20); inc.tell(told[ntold:ntold + k]); ntold += k
                if kind == "add":
                    a = rng.randrange(natoms)
                    facts = facts + ["(: add-e%d-%s (Node a%d %s) (STV %d 1))" % (step, case, a, case, rng.random() < 0.5)]
                if kind == "drop" and len(facts) > 1:
                    i = rng.randrange(len(facts)); facts = facts[:i] + facts[i + 1:]
            kinds[kind] = kinds.get(kind, 0) + 1
            qs = g["queries"]
            d0, e0 = inc.n["dirty_ops"], inc.n["evals"]
            if mode == "copy":
                a = inc.ask(facts, qs, case=case)
            else:
                held[:] = facts                                   # same object, edited in place
                if mode == "observe":
                    inc.observe(case, held); a = inc.ask(None, qs, case=case)
                else:
                    a = inc.ask(held, qs, case=case)
            dirty += inc.n["dirty_ops"] - d0; evals += inc.n["evals"] - e0
            full = pln.Kernel(incremental=False); full.add_rules(g["rules"]); full.tell(told[:ntold])
            b = full.ask(facts, qs, case=case); full.close()
            for q in a:
                nask += 1
                x, y = a[q], b[q]
                if x[0] != y[0] or (x[0] == "point" and abs(x[1] - y[1]) > TOL) or (x[0] == "decline" and x[1] != y[1]):
                    fails += 1
                    if fails <= 5:
                        print("FAIL seed=%d step=%d kind=%s q=%s inc=%r full=%r" % (seed, step, kind, q, x, y))
                elif x[0] == "point":
                    worst = max(worst, abs(x[1] - y[1]))
        inc.close()
    print("EDITS sequences=%d modes=%s steps=%d answers=%d edits=%s worst=%.3e dirty_ops=%d over %d evals fails=%d -> %s" % (
        n, nmode, steps, nask, kinds, worst, dirty, evals, fails, "PASS" if fails == 0 else "FAIL"), flush=True)
    return fails == 0


def device_edit():
    """S5 edit cost on the device example (M=1000): flip device 500's first
    report, re-run the dirty ops, compare with a fresh plan; and the O(1)
    touch test (slot map) for that report's factor and observation."""
    from fixtures import device_gen
    ok = True
    for pairs in (False, True):
        m = device_gen.device(1000)
        if not pairs:
            m["pairs"] = []
        p = jsg.Plan(m)
        ev = [v for _, v in m["evidence"]]
        p.run(ev)
        i = 2 * 500                                       # observation index of Y_500
        ts, nd = [], None
        for r in range(201):
            ev[i] = 1 - ev[i]
            t0 = time.thread_time(); p.set_obs(i, ev[i]); out = p.run_dirty(); ts.append(time.thread_time() - t0)
            nd = out["ndirty"]
        m2 = dict(m); m2["evidence"] = [[v, ev[k]] for k, (v, _) in enumerate(m["evidence"])]
        q = jsg.Plan(m2); ref = q.run([v for _, v in m2["evidence"]])
        d = max(abs(a - b) for v in ref["marg"] for a, b in zip(out["marg"][v], ref["marg"][v]))
        if pairs:
            d = max(d, max(abs(a - b) for a, b in zip(out["pairs"], ref["pairs"])))
        fid = 2 + 3 * 500 + 1                             # the factor P(Y_500 | X_500, R)
        slot, oslot = p.factor_slot(fid), p.obs_slot(i)
        t0 = time.perf_counter()
        for _ in range(100000):
            p.factor_slot(fid)
        tslot = (time.perf_counter() - t0) / 100000
        good = d <= 1e-12 and nd < 0.05 * p.stats()["nops"]
        ok = ok and good
        print("DEVICE_EDIT M=1000 pairs=%s ops=%d dirty=%d edit_us(median)=%.2f max|incr-fresh|=%.3e slot(Y500 factor)=%r obs_slot=%d slot_lookup_us=%.2f -> %s" % (
            pairs, p.stats()["nops"], nd, 1e6 * sorted(ts)[100], d, slot, oslot, 1e6 * tslot, "PASS" if good else "FAIL"), flush=True)
        p.close(); q.close()
    return ok


def grids():
    """S6: synthetic k x k grids (pairwise Ising-like factors), default budget.
    w20 must decline (route budget-*) and the decision must take < 1 ms of
    thread CPU in the planner (jsg_compile); the Python model hand-off is
    reported separately."""
    L = jsg.lib()
    ok = True
    for w in (5, 10, 12, 20, 30):
        idx = lambda i, j: i * w + j
        fs = [{"vars": [idx(i, j)], "table": [0.6, 0.4]} for i in range(w) for j in range(w)]
        for i in range(w):
            for j in range(w):
                if j + 1 < w: fs.append({"vars": [idx(i, j), idx(i, j + 1)], "table": [0.9, 0.1, 0.2, 0.8]})
                if i + 1 < w: fs.append({"vars": [idx(i, j), idx(i + 1, j)], "table": [0.9, 0.1, 0.2, 0.8]})
        model = {"card": [2] * (w * w), "factors": fs, "evidence": [], "queries": [0], "pairs": []}
        tc, tp, res = [], [], None
        mm = L.jsg_model_new(w * w, jsg._iarr(model["card"]))
        L.jsg_model_add_factors(mm, len(fs), jsg._iarr([len(f["vars"]) for f in fs]), jsg._iarr([v for f in fs for v in f["vars"]]),
                                jsg._darr([float(t) for f in fs for t in f["table"]]))
        for r in range(21):
            L.jsg_set_budget(pln.BUDGET_WORK, pln.BUDGET_TABLE)
            t0 = time.thread_time(); pp = L.jsg_compile(mm, 0, jsg._iarr([]), 1, jsg._iarr([0]), 0, jsg._iarr([]), 0, 0); tc.append(time.thread_time() - t0)
            L.jsg_set_budget(0, 0)
            kind = L.jsg_last_error_kind()
            if pp:
                L.jsg_plan_free(pp)
            t0 = time.thread_time()
            try:
                pl = jsg.Plan(model, budget=(pln.BUDGET_WORK, pln.BUDGET_TABLE)); res = ("admit", pl.stats()["work_units"], pl.stats()["max_clique_states"]); pl.close()
            except jsg.BudgetError as b:
                res = (b.kind, b.detail)
            tp.append(time.thread_time() - t0)
        L.jsg_model_free(mm)
        med = lambda xs: 1e3 * sorted(xs)[len(xs) // 2]
        good = (res[0] != "admit") if w >= 20 else True
        if w == 20:                                       # the order's target; w30 is reported, not gated
            good = good and med(tc) < 1.0
        ok = ok and good
        print("GRID w%d vars=%d route=%s decision_ms(C, median of 21)=%.3f with_python_model_ms=%.3f load1=%s -> %s" % (
            w, w * w, res, med(tc), med(tp), open("/proc/loadavg").read().split()[0], "PASS" if good else "FAIL"), flush=True)
    return ok


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "edits"
    if what == "edits":
        ok = edit_sequences(int(sys.argv[2]) if len(sys.argv) > 2 else 1000,
                            modes=tuple(sys.argv[3].split(",")) if len(sys.argv) > 3 else ("copy",))
    elif what == "device":
        ok = device_edit()
    elif what == "grid":
        ok = grids()
    sys.exit(0 if ok else 1)
