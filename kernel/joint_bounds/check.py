"""Acceptance 1 (and 2 for suite files): C [lo, hi] against the rational
oracle answers stored in a fixture file. Usage: python3 check.py FILE..."""
import json
import sys
from fractions import Fraction as F

import jb
import recheck
import worldtable
from fixtures import randcases

TOL = 1e-9
STATS = {"c_cert_ends": 0, "c_cert_declined": 0}


def run_case(c):
    """(status, [(lo, hi, raw_lo, raw_hi, how)] per query) from the C path."""
    if c["kind"] == "lp":
        W, cons, ev, qs = randcases.lp_args(c)
        st, lay, res = jb.lp(W, cons, ev, qs)
        out = []
        for q, r in zip(qs, res):
            # C exact re-check first; the Python re-check (and its exact fallback) only where C declines
            (clo, chi), codes = jb.certify(W, cons, ev, q, lay, r) if r["status"] == 0 else ((None, None), (9, 9))
            cert = recheck.certify(W, cons, ev, q, lay, r)
            if cert is None:
                return "infeasible", st, []
            L, U, how = cert
            lo = clo if clo is not None else recheck.down(L)
            hi = chi if chi is not None else recheck.up(U)
            STATS["c_cert_ends"] += 2
            STATS["c_cert_declined"] += (clo is None) + (chi is None)
            out.append((lo, hi, r["lo"], r["hi"], how))
        return "ok", st, out
    st, res = worldtable.run(c, jb)
    if st == 2:
        return "evidence-zero", st, []
    return "ok", st, [(r["lo"], r["hi"], r["raw_lo"], r["raw_hi"], None) for r in res]


def main(paths):
    agg = {"cases": 0, "queries": 0, "fail": 0, "status_mismatch": 0, "worst_gap": 0.0, "worst_gap_lp": 0.0, "worst_gap_vertex": 0.0, "narrower": 0,
           "raw_worst_gap": 0.0, "raw_narrower": 0, "recheck_ends": 0, "recheck_failed": 0, "infeasible": 0,
           "evidence_zero": 0, "overcommit": 0, "suite_queries": 0, "suite_unsound": 0,
           "suite_worst_excess": 0.0, "oracle_vs_suite_exact_mismatch": 0, "oracle_vs_suite_float_worst": 0.0, "independent_unsound": 0, "C_infeasible_flag_mismatch": 0}
    fails = []
    for path in paths:
        for line in open(path):
            c = json.loads(line)
            o = c["oracle"]
            agg["cases"] += 1
            status, cst, out = run_case(c)
            if status != o["status"]:
                agg["status_mismatch"] += 1
                fails.append((c["id"], "status", status, o["status"]))
                continue
            if status == "infeasible":
                agg["infeasible"] += 1
                agg["C_infeasible_flag_mismatch"] += cst != 1
                continue
            if status == "evidence-zero":
                agg["evidence_zero"] += 1
                continue
            agg["overcommit"] += bool(o.get("overcommit"))
            agg["independent_unsound"] += bool(o.get("independent_unsound"))
            for (lo, hi, rlo, rhi, how), (el, eh) in zip(out, o["exact"]):
                agg["queries"] += 1
                L, U = F(*el), F(*eh)
                gap = max(float(abs(F(lo) - L)), float(abs(F(hi) - U)))
                rgap = max(float(abs(F(rlo) - L)), float(abs(F(rhi) - U)))
                agg["worst_gap"] = max(agg["worst_gap"], gap)
                kk = "worst_gap_" + c["kind"]
                agg[kk] = max(agg[kk], gap)
                agg["raw_worst_gap"] = max(agg["raw_worst_gap"], rgap)
                narrow = F(lo) > L or F(hi) < U
                agg["narrower"] += narrow
                agg["raw_narrower"] += F(rlo) > L or F(rhi) < U
                if "suite" in c or "suite_float" in c:
                    agg["suite_queries"] += 1
                    if "suite" in c:
                        sl, sh = (F(*x) for x in c["suite"][0])
                        agg["oracle_vs_suite_exact_mismatch"] += (sl, sh) != (L, U)
                        sound = F(lo) <= sl and F(hi) >= sh
                        if sl < F(1, 2) < sh and c.get("independent_suite") not in (None, 0.5):
                            agg["overcommit"] += 1
                    else:
                        sl, sh = (F(x) for x in c["suite_float"][0])
                        agg["oracle_vs_suite_float_worst"] = max(agg["oracle_vs_suite_float_worst"],
                                                                 float(abs(sl - L)), float(abs(sh - U)))
                        sound = F(lo) <= sl + F(TOL) and F(hi) >= sh - F(TOL)
                    agg["suite_unsound"] += not sound
                    excess = float((F(hi) - F(lo)) - (sh - sl))
                    agg["suite_worst_excess"] = max(agg["suite_worst_excess"], excess)
                    if not sound or excess > TOL:
                        fails.append((c["id"], "suite", lo, hi, float(sl), float(sh)))
                if how:
                    agg["recheck_ends"] += 2
                    agg["recheck_failed"] += how.count("fallback")
                if narrow or gap > TOL:
                    agg["fail"] += 1
                    fails.append((c["id"], lo, hi, float(L), float(U)))
    agg.update(STATS)
    print(json.dumps(agg))
    for f in fails[:20]:
        print("FAIL", f)
    print("CHECK ->", "PASS" if not fails else "FAIL")
    return not fails


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1:]) else 1)
