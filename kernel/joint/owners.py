"""S3: shared owners as Gauss-quadrature latents, and master's STV confidence.

An owner with law Beta(a, b) used u times in one graph enters N(theta) and
Z(theta) as a polynomial of degree <= u.  An n-point Gauss rule for the Beta
weight integrates degree <= 2n - 1 exactly, so one discrete latent variable
with n = ceil((u + 1) / 2) states (node theta_i, prior weight w_i) gives E[N]
and E[Z] exactly (design section 1, "Shared parameters").  The second moments
E[N^2], E[NZ], E[Z^2] are degree 2u; they come from a doubled model (two
copies of the world bits that share the latents), with n = u + 1 nodes.

Owner models use the S0 owner format (oracles/__init__.py): factor entries are
numbers, "p/q" strings, "t<k>" (owner k's rate) or "1-t<k>";
model["owners"] = [[alpha, beta], ...].  An owner may also be a point:
["point", s] (c = 1), which is substituted.

Master's answer (event_node.pl:154-159, event_values.pl:366-372, as recorded
in fixtures/joint/master_sv/README.md):
  S = E[N]/E[Z];  Q = E[(N - S Z)^2];  Var Z = E[Z^2] - E[Z]^2
  V = min(S(1-S), (Q + max(S, 1-S) sqrt(Var Z Q)) / E[Z]^2)
  confidence: s' = S clipped to [1e-6, 1-1e-6], n = s'(1-s')/V - 1, c = n/(n+k)
"""
import math, os, sys
from fractions import Fraction

import numpy as np

_here = os.path.dirname(os.path.abspath(__file__))
if _here not in sys.path:
    sys.path.insert(0, _here)
import jsg  # noqa: E402

QMAX = 256          # nodes per owner; above this the owner is declined (tag owner-degree)


class OwnerDecline(Exception):
    def __init__(self, tag, detail=""):
        Exception.__init__(self, tag, detail)
        self.tag, self.detail = tag, detail


def nodes_for(uses, moments=False):
    """Gauss points needed for an owner used ``uses`` times."""
    return uses + 1 if moments else (uses + 2) // 2


_gcache = {}


def gauss_beta(a, b, n):
    """n-point Gauss rule for the Beta(a, b) law on [0, 1]: (nodes, weights),
    weights summing to 1.  Golub-Welsch on the shifted Jacobi recurrence
    (weight (1-x)^al (1+x)^be on [-1, 1], al = b-1, be = a-1, t = (1+x)/2)."""
    key = (float(a), float(b), n)
    r = _gcache.get(key)
    if r is not None:
        return r
    al, be = float(b) - 1.0, float(a) - 1.0
    if n == 1:
        r = ([a / (a + b)], [1.0])
        _gcache[key] = r
        return r
    j = np.arange(n, dtype=float)
    s = 2.0 * j + al + be
    diag = np.empty(n)
    diag[0] = (be - al) / (al + be + 2.0)
    if n > 1:
        diag[1:] = (be * be - al * al) / (s[1:] * (s[1:] + 2.0))
    jj = np.arange(1, n, dtype=float)
    s1 = 2.0 * jj + al + be
    off = np.sqrt(4.0 * jj * (jj + al) * (jj + be) * (jj + al + be) / (s1 * s1 * (s1 + 1.0) * (s1 - 1.0)))
    T = np.diag(diag) + np.diag(off, 1) + np.diag(off, -1)
    x, V = np.linalg.eigh(T)
    w = V[0, :] ** 2
    w = w / w.sum()
    t = (1.0 + x) / 2.0
    r = ([float(v) for v in t], [float(v) for v in w])
    _gcache[key] = r
    return r


def _entry(e):
    """('c', value) | ('t', k) | ('1-t', k)."""
    if isinstance(e, str):
        if e.startswith("1-t"):
            return ("1-t", int(e[3:]))
        if e.startswith("t"):
            return ("t", int(e[1:]))
        return ("c", float(Fraction(e)))
    return ("c", float(e))


def owner_uses(model):
    """Uses per owner: the number of factors whose table mentions it (each
    factor's table is linear in each owner's rate)."""
    uses = [0] * len(model.get("owners", []))
    for f in model["factors"]:
        ks = {_entry(e)[1] for e in f["table"] if _entry(e)[0] != "c"}
        for k in ks:
            uses[k] += 1
    return uses


def quadrature_model(model, moments=False, qmax=QMAX):
    """Rewrite an owner model as a plain factor model with one latent per
    non-point owner.  moments=False: one copy, n = ceil((u+1)/2).
    moments=True: two copies of the world variables sharing the latents,
    n = u + 1, queries become pairs (q, q') at value 1.
    Returns (model, info) with info = {"latents": {k: (var, n)}, "copy": map}."""
    owners = model.get("owners", [])
    card = list(model["card"])
    nv = len(card)
    uses = owner_uses(model)
    ncopy = 2 if moments else 1
    out = {"card": card * ncopy, "factors": [], "evidence": [], "queries": [], "pairs": []}
    lat = {}
    for k, law in enumerate(owners):
        if uses[k] == 0 or (isinstance(law[0], str) and law[0] == "point"):
            continue
        n = nodes_for(uses[k], moments)
        if n > qmax:
            raise OwnerDecline("owner-degree", "owner %d used %d times needs %d nodes > %d" % (k, uses[k], n, qmax))
        a, b = float(Fraction(law[0])) if isinstance(law[0], str) else float(law[0]), \
            float(Fraction(law[1])) if isinstance(law[1], str) else float(law[1])
        th, w = gauss_beta(a, b, n)
        lat[k] = (len(out["card"]), n, th)
        out["card"].append(n)
        out["factors"].append({"vars": [lat[k][0]], "table": list(w)})

    def point(k):
        return float(Fraction(owners[k][1])) if isinstance(owners[k][1], str) else float(owners[k][1])

    for f in model["factors"]:
        ents = [_entry(e) for e in f["table"]]
        ks = sorted({e[1] for e in ents if e[0] != "c" and e[1] in lat})
        for c in range(ncopy):
            scope = [lat[k][0] for k in ks] + [v + c * nv for v in f["vars"]]
            tab = []
            sizes = [lat[k][1] for k in ks]
            nl = 1
            for s in sizes:
                nl *= s
            for li in range(nl):
                idx, r = {}, li
                for k, s in zip(reversed(ks), reversed(sizes)):
                    idx[k] = r % s; r //= s
                for kind, x in ents:
                    if kind == "c":
                        tab.append(x)
                    else:
                        th = lat[x][2][idx[x]] if x in lat else point(x)
                        tab.append(th if kind == "t" else 1.0 - th)
            out["factors"].append({"vars": scope, "table": tab})
    for c in range(ncopy):
        out["evidence"] += [[v + c * nv, x] for v, x in model.get("evidence", [])]
    qs = list(model.get("queries", []))
    if moments:
        out["queries"] = qs
        out["pairs"] = [[q, 1, q + nv, 1] for q in qs]
    else:
        out["queries"] = qs
    return out, {"latents": {k: (v, n) for k, (v, n, _) in lat.items()}, "nv": nv}


def answer(S, r_nn, r_nz, r_zz, k=800):
    """Master's event_node_answer from the scale-free ratios E[N^2]/E[Z]^2,
    E[NZ]/E[Z]^2, E[Z^2]/E[Z]^2; returns (S, V, confidence)."""
    q = r_nn - 2.0 * S * r_nz + S * S * r_zz
    vz = r_zz - 1.0
    q = max(q, 0.0); vz = max(vz, 0.0)
    V = min(S * (1.0 - S), q + max(S, 1.0 - S) * math.sqrt(vz * q))
    sp = min(max(S, 1e-6), 1.0 - 1e-6)
    if V <= 0.0:
        return S, V, 1.0
    n = sp * (1.0 - sp) / V - 1.0
    if n <= 0.0:
        return S, V, 0.0
    return S, V, n / (n + float(k))


def evaluate_owner_model(model, query, confidence=True, k=800, qmax=QMAX):
    """S (and V, confidence) of P(query = 1 | evidence) for an owner model."""
    m1, _ = quadrature_model(dict(model, queries=[query]), False, qmax)
    r1 = jsg.evaluate(m1)
    if r1.get("impossible"):
        return {"impossible": True}
    S = r1["marg"][query][1]
    out = {"S": S, "logz": r1["logz"]}
    if confidence:
        m2, _ = quadrature_model(dict(model, queries=[query]), True, qmax)
        r2 = jsg.evaluate(m2)
        rzz = math.exp(r2["logz"] - 2.0 * r1["logz"])
        out.update(r_nn=r2["pairs"][0] * rzz, r_nz=r2["marg"][query][1] * rzz, r_zz=rzz)
        out["S"], out["V"], out["confidence"] = answer(S, out["r_nn"], out["r_nz"], rzz, k)
    return out
