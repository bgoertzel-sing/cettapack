"""The C exact re-check must accept exactly the bases the Python exact
re-check accepts. For every feasible LP fixture, the C bases plus mutated
ones (one basic column replaced by a random nonbasic column, a redundant
row marker added or removed) are judged by both; any disagreement, or a C
acceptance whose value is not the exact optimum rounded outward, fails.
Usage: python3 cert_adversarial.py FIXTURE..."""
import json
import random
import sys
from fractions import Fraction as F

import jb
import recheck


def main(paths):
    rng = random.Random(7)
    n = agree = accepted = rejected = declined = bad = 0
    for path in paths:
        for line in open(path):
            c = json.loads(line)
            if c["kind"] != "lp" or c["oracle"]["status"] != "ok":
                continue
            W, ev = c["worlds"], c["evidence"]
            cons = [(e, cd, F(*a), F(*b)) for e, cd, a, b in c["constraints"]]
            q = c["queries"][0]
            st, lay, res = jb.lp(W, cons, ev, [q])
            r = res[0]
            A, b = recheck.standard_form(W, cons, ev, lay)
            cvec = [F((q & ev) >> k & 1) if k < W else F(0) for k in range(lay["ncols"])]
            exact = [F(*x) for x in c["oracle"]["exact"][0]]
            for trial in range(6):
                for sense, key in ((1, "basis_lo"), (-1, "basis_hi")):
                    basis = list(r[key])
                    if trial:
                        i = rng.randrange(len(basis))
                        if rng.random() < 0.15:
                            basis[i] = -1 if basis[i] >= 0 else rng.randrange(lay["ncols"])
                        else:
                            basis[i] = rng.choice([j for j in range(lay["ncols"]) if j not in basis] or [basis[i]])
                    rr = dict(r, basis_lo=basis, basis_hi=basis)
                    (vlo, vhi), codes = jb.certify(W, cons, ev, q, lay, rr)
                    code = codes[0] if sense == 1 else codes[1]
                    v = vlo if sense == 1 else vhi
                    py = recheck.check_basis(A, b, [sense * x for x in cvec], basis)
                    n += 1
                    if code == 2 or code == 3:
                        declined += 1
                        continue
                    ok_c = code == 0
                    agree += ok_c == (py is not None)
                    if ok_c:
                        accepted += 1
                        e = exact[0] if sense == 1 else exact[1]
                        if (sense == 1 and not (F(v) <= e and e - F(v) < F(1, 10**14))) or \
                           (sense == -1 and not (F(v) >= e and F(v) - e < F(1, 10**14))):
                            bad += 1
                    else:
                        rejected += 1
    res = {"judged": n, "agree": agree, "c_accepted": accepted, "c_rejected": rejected, "c_declined": declined,
           "accepted_not_outward_exact": bad}
    print(json.dumps(res))
    ok = agree == n - declined and bad == 0
    print("CERT ADVERSARIAL ->", "PASS" if ok else "FAIL")
    return ok


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1:]) else 1)
