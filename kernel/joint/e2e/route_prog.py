"""jsg-integrate e2e: route a recorded ChainerGame program (cg_record.py) through the joint tier.

    python3 route_prog.py <recorded.metta> <routed.metta> [--chainer]

The routed program runs in CeTTa. Every statement still reaches the joint tier as a MeTTa atom
(jsg_route.pl -> jsg_tier.py, in process): rules -> jsg_rules, a history or resolved case ->
jsg_tell, a round's observation -> jsg_observe, a round's queries -> one jsg_ask. Each key's answer
prints with its route tag: (answer <key> jsg|bounded <p>) or, on DECLINE, the key goes to the chainer.
The compileadds are deferred: they are filed as (jsg-pending <i> <stmt>) and compiled into the
chainer's KB only when a key is declined (jsg-fallback, route_lib.metta), so a run without declines
never loads or compiles the chainer KB. --chainer: import the chainer up front (needed for a
fallback; without it a decline prints (answer <key> decline <why>) and is counted).
"""
import sys

src, dst = sys.argv[1], sys.argv[2]
chainer = "--chainer" in sys.argv[3:]
HERE = __import__("os").path.dirname(__import__("os").path.abspath(__file__))

ADD = "!(compileadd cgkb "
lines = [ln.rstrip("\n") for ln in open(src)]
out = ["!(callPredicate (Predicate (consult \"%s/jsg_route.pl\")))" % HERE,
       "!(import! &self %s/route_lib)" % HERE]
if chainer:
    out.insert(0, lines[0])                      # the recorded program's chainer import
pend = []                                        # statements of the current segment
obs = {}                                         # case -> its observation statements (told again at resolve)
npend = 0
rules_done = False
qs = []                                          # current round's keys
budget = None
rules = []


def is_rule(s):
    """(: name (Implication A C) tv): the tier's rule form, ground or a template over $vars."""
    p = s.split(None, 2)
    return len(p) == 3 and p[0] == "(:" and p[2].startswith("(Implication ")


def stmt(ln):
    assert ln.startswith(ADD) and ln.endswith(")"), ln
    return ln[len(ADD):-1]


def file_pending(stmts):
    global npend
    for s in stmts:
        out.append("(jsg-pending %d %s)" % (npend, s))
        npend += 1


def flush_queries():
    global qs
    if qs:
        case = qs[0].split()[-1].rstrip(")")
        out.append("!(jsg-round %s (%s) %d)" % (case, " ".join(qs), budget))
        qs = []


for ln in lines[1:]:
    if ln.startswith(ADD):
        flush_queries()
        s = stmt(ln)
        if is_rule(s):                           # by shape, not by '$': unknown-dependence rules are ground
            if not rules_done:
                rules.append(s); file_pending([s]); continue
            out.append("!(jsg-rules (%s))" % s); file_pending([s]); continue   # a late rule: its own call
        if not rules_done:                       # the rules go to the tier in one call
            out.append("!(jsg-rules (%s))" % " ".join(rules))
        rules_done = True
        pend.append(s)
    elif ln.startswith("!(query "):
        _, b, kb, rest = ln.split(" ", 3)
        budget = int(b)
        key = rest[len("(: $prf "):-len(" $tv))")]
        case = key.split()[-1].rstrip(")")
        if pend:                                 # the round's observation
            out.append("!(jsg-observe %s (%s))" % (case, " ".join(pend))); file_pending(pend)
            obs[case] = pend; pend = []
        qs.append(key)
    elif ln.startswith(";@resolve "):
        flush_queries()
        case = ln.split()[1]
        told = obs.pop(case, []) + pend
        out.append("!(jsg-tell (%s))" % " ".join(told)); file_pending(pend); pend = []
    elif ln.startswith(";@round") or not ln.strip():
        flush_queries()
    else:
        raise SystemExit("unrouted line: " + ln[:120])
flush_queries()
assert not pend, "statements after the last resolve"
out.append("!(jsg-stats)")
open(dst, "w").write("\n".join(out) + "\n")
print("routed", dst, "pending", npend)
