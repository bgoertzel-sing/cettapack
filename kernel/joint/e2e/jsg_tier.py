"""jsg-integrate e2e: the joint tier inside a CeTTa process, called through SWI janus (jsg_route.pl).

A MeTTa atom arrives as nested python lists (symbols as str, numbers as int/float); a variable
arrives as the string "$_vN" (jsg_route.pl names them). ``render`` gives the statement text
the kernel reads. ``ask`` answers a round's keys with a route tag per key:
    (answer <key> jsg <p>)        the joint tier's point answer
    (answer <key> bounded <p> <lo> <hi>)  S4 bounded route (point inside the sound interval [lo, hi])
    (decline <key> <why>)         the tier declines; the routed program sends the key to the chainer
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pln  # noqa: E402

_K = None
FORCE = int(os.environ.get("JSG_FORCE_DECLINE", "0"))   # test only: decline every FORCE-th key
STATS = {"rules": 0, "told": 0, "observed": 0, "keys": 0, "jsg": 0, "bounded": 0, "decline": 0, "tier_s": 0.0}


def render(t):
    if isinstance(t, list):
        return "(" + " ".join(render(x) for x in t) + ")"
    return str(t)


def _k():
    global _K
    if _K is None:
        _K = pln.Kernel()
    return _K


def stats_line():
    return " ".join("%s=%s" % kv for kv in sorted(stats().items()))


def rules(stmts):
    t0 = time.perf_counter()
    lines = [render(s) for s in stmts]
    _k().add_rules(lines)
    STATS["rules"] += len(lines); STATS["tier_s"] += time.perf_counter() - t0
    return len(lines)


def tell(stmts):
    t0 = time.perf_counter()
    lines = [render(s) for s in stmts]
    _k().tell(lines)
    STATS["told"] += len(lines); STATS["tier_s"] += time.perf_counter() - t0
    return len(lines)


def observe(case, stmts):
    t0 = time.perf_counter()
    lines = [render(s) for s in stmts]
    _k().observe(str(case), lines)
    STATS["observed"] += len(lines); STATS["tier_s"] += time.perf_counter() - t0
    return len(lines)


def ask(case, keys):
    t0 = time.perf_counter()
    atoms = [render(k) for k in keys]
    ans = _k().ask(None, atoms, case=str(case))
    out = []
    for k in keys:
        a = ans[pln.parse(k) if isinstance(k, str) else tuple(str(x) for x in k)]
        if FORCE and (STATS["keys"] + len(out)) % FORCE == 0:   # test hook: exercise the DECLINE path
            a = ("decline", "forced")
        if a[0] == "point":
            out.append(["answer", k, "jsg", float(a[1])]); STATS["jsg"] += 1
        elif a[0] == "bounded":
            out.append(["answer", k, "bounded", float(a[1]), float(a[2]), float(a[3])]); STATS["bounded"] += 1
        else:
            out.append(["decline", k, str(a[1]) if len(a) > 1 else str(a[0])]); STATS["decline"] += 1
    STATS["keys"] += len(keys); STATS["tier_s"] += time.perf_counter() - t0
    return out


def stats():
    return dict(STATS, tier_s=round(STATS["tier_s"], 6))
