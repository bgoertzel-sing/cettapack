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


def run_case(c):
    """(status, [(lo, hi, raw_lo, raw_hi, how)] per query) from the C path."""
    if c["kind"] == "lp":
        W, cons, ev, qs = randcases.lp_args(c)
        st, lay, res = jb.lp(W, cons, ev, qs)
        out = []
        for q, r in zip(qs, res):
            cert = recheck.certify(W, cons, ev, q, lay, r)
            if cert is None:
                return "infeasible", st, []
            L, U, how = cert
            out.append((recheck.down(L), recheck.up(U), r["lo"], r["hi"], how))
        return "ok", st, out
    st, res = worldtable.run(c, jb)
    if st == 2:
        return "evidence-zero", st, []
    return "ok", st, [(r["lo"], r["hi"], r["raw_lo"], r["raw_hi"], None) for r in res]


def main(paths):
    agg = {"cases": 0, "queries": 0, "fail": 0, "status_mismatch": 0, "worst_gap": 0.0, "narrower": 0,
           "raw_worst_gap": 0.0, "raw_narrower": 0, "recheck_ends": 0, "recheck_failed": 0, "infeasible": 0,
           "evidence_zero": 0, "overcommit": 0, "independent_unsound": 0, "C_infeasible_flag_mismatch": 0}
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
                agg["raw_worst_gap"] = max(agg["raw_worst_gap"], rgap)
                narrow = F(lo) > L or F(hi) < U
                agg["narrower"] += narrow
                agg["raw_narrower"] += F(rlo) > L or F(rhi) < U
                if how:
                    agg["recheck_ends"] += 2
                    agg["recheck_failed"] += how.count("fallback")
                if narrow or gap > TOL:
                    agg["fail"] += 1
                    fails.append((c["id"], lo, hi, float(L), float(U)))
    print(json.dumps(agg))
    for f in fails[:20]:
        print("FAIL", f)
    print("CHECK ->", "PASS" if not fails else "FAIL")
    return not fails


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1:]) else 1)
