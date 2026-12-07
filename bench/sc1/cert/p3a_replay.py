#!/usr/bin/env python3
"""p3a_replay.py -- independent replayer of P3A certificates (t-2026-12-07-cettapack-sc-p3a-certificates).

Recomputes every certified native answer of a PLN-kernel pack from its certificate (cert.json, written by p3a_emit.py)
and accepts or rejects it with a reason. It shares no code with the kernel (bench/s1/kernel/pln_kernel3.c, tvf3.h,
tvi3.h, CeTTa src/cettapack_pln.c) or the exporter (export_kb3.py, cpx_exp.c), and imports nothing from this repository:
only the Python standard library. Every truth-value function below is written from the chainer's own TV library,
PeTTaChainer tv_formulas.metta as shipped in the router's image (sha256 47cc63d87fafa144ae9db05e48fd1718342256ba675aa964
682a0f8f5c5a7d92), and from the chainer rule files for folds and revision; each function names the lines it implements.
The DAG file (kb.dag), the map (kb.map) and the registry are read as data, to bind the certificate to the pack.

usage: p3a_replay.py CERT [--dag F] [--map F] [--registry F] [--override F] [--tvlib F] [--decl F] [--manifest F]
                          [--entry DIR] [--replay F] [--served-out F] [--use closed|open] [--json]
                          [--coverage replay|all] [--refs served,chainer|none]
       --entry DIR = --dag DIR/kb.dag --map DIR/kb.map --decl DIR/decl.json --manifest DIR/manifest.json
P3B (t-2026-12-07-cettapack-sc-p3b-cert-coverage-fixtures):
  coverage   the certificate must hold a record for every DAG root of every query the pack serves natively. The list of
             those queries is read here, from the residual replay file itself (--replay; its hash is the certificate's
             residual): every (pln-qi STEPS KB NK PAT STMT PS) and (pln-qi-eff RQ G LAST EFFS STEPS KB NK PAT STMT PS) call
             in it, parsed by this file's own s-expression reader, bound to a DAG query through kb.map (NK and STMT).
             --coverage all (packs served without a router replay: w1/w3/w4, brag) requires every query of kb.dag.
             The full context needs one of the two (--coverage replay is the default when --replay is given);
             without either the verdict is CONTEXT_MISSING. A query absent from the certificate -> COVERAGE_MISSING.
  references every non-empty certified answer must carry both references, 'served' (what the router printed from the
             kernel) and 'chainer' (the chainer's value); a missing one is REFERENCE_MISSING, not a skipped comparison.
             --refs none disables this for diagnostics only (never in the router or an acceptance run).
  --empty-proofs skip (diagnostic, for packs the router does not serve natively, e.g. w2): an empty child of X or R (an
             inversion found inconsistent) is no proof and is skipped, and an inconsistent V/W inversion needs no premise
             value. Default: reject (EMPTY_CHILD), as in P3A; the router never passes this option.
P4A (t-2026-12-07-cettapack-sc-p4a-w2-intervals; docs/p4a-w2-intervals.md):
  no proof   the default semantics is now --empty-proofs propagate, the semantics of the fixed kernel (pln_kernel4): an
             empty premise of M, C, V, W, U makes the node empty (the chainer's rule does not fire), X and R skip empty
             proofs and are empty when every proof is; an empty child of any other op is still EMPTY_CHILD. A node is
             accepted only with the emptiness this semantics recomputes. On a pack with no empty child under an answer
             (every router certificate so far) the verdicts are those of P3A/P3B. --empty-proofs reject = P3A's strict
             semantics, --empty-proofs skip = P3B's diagnostic.
  contracts  observation:full-closure-tv (metric bit-exact float64, eps 0) and observation:full-closure-interval (metric
             'full-closure interval float64 outward-rounded p4a-iv-1', eps {s, c} = the pack declaration's): the required references are served and oracle (the
             exact full-closure value); a chainer value is information only (chainer_b100) and never compared.
  intervals  every interval answer is recomputed here with this file's own outward-rounded interval arithmetic (exact
             rationals, then the nearest double outward), from the leaves: the influence mass of every node (exact),
             the pruned set (iota <= tau, structural emptiness and range premise from kb.dag), each node's value or box;
             a certified box must contain the recomputed one, an exact node must be bit-identical; then the pruned mass
             (<= budget eps_s), the composed bound E_s = sum mass + sum_X iota*hull excess + 2^-48 sum_MPbox iota + C n^2
             w^2 with C = 0, the recomputed root width <= E_s <= eps_s, the certified interval widths <= eps, and the
             oracle reference inside the interval. Reason codes IV_NOT_CONTAINED PRUNE_RULE MASS_UNDERSTATED
             MASS_OVER_BUDGET MASS_DOMAIN COMPOSED_BOUND COMPOSITION_FALSE EPS_EXCEEDED EPS_MISMATCH ORACLE_OUTSIDE.
prints a verdict line:
       P3A_REPLAY ACCEPT answers=N nodes=M ms=T            exit 0
       P3A_REPLAY REJECT reason=CODE where=... detail=...  exit 1     (the first failing check; checks run in a fixed order)
reason codes: SCHEMA_INVALID SELF_HASH_MISMATCH SIG_HASH_MISMATCH DEP_HASH_MISMATCH RESIDUAL_MISMATCH METRIC_INVALID
              RULE_ID_MISMATCH SCOPE_VIOLATION DAG_MISMATCH FOLD_ORDER SIDE_CONDITION_MISSING SIDE_CONDITION_FALSE
              EMPTY_CHILD TV_MISMATCH ANSWER_LIST_MISMATCH CONTEXT_MISSING COVERAGE_MISSING REFERENCE_MISSING
--standalone: recompute from the certificate alone (no DAG, registry or dependency files): TVs, side conditions and the
       P9/KB order rules are checked; rule IDs, scopes against the registry, dependency hashes and the DAG binding of
       DAG-ordered folds are not. The router and every acceptance run use the full context.
"""
import hashlib
import json
import math
import os
import re
import struct
import sys
import time
from fractions import Fraction

CERT_VERSION = 'p3a-cert-1'
EXACT_METRIC = 'bit-exact float64'
P4A_METRIC = 'full-closure interval float64 outward-rounded p4a-iv-1'
FULL_CLOSURE = ('observation:full-closure-tv', 'observation:full-closure-interval')


class Reject(Exception):
    def __init__(self, reason, where, detail=''):
        Exception.__init__(self, reason)
        self.reason, self.where, self.detail = reason, where, detail


# ---------------------------------------------------------------- hashing (canonical JSON, the binding of a record)
def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def h(obj):
    return hashlib.sha256(canonical(obj).encode()).hexdigest()


def file_sha(path):
    if path is None or not os.path.exists(path):
        return hashlib.sha256(b'').hexdigest()
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def without(d, key):
    return {k: v for k, v in d.items() if k != key}


# ---------------------------------------------------------------- floats as exact bits
def fx(x):
    """a certified float: hex string (float.hex) -> float, exact"""
    if not isinstance(x, str):
        raise Reject('SCHEMA_INVALID', 'float', 'certified float %r is not a hex string' % (x,))
    return float.fromhex(x)


def bits(x):
    return struct.pack('>d', x)


def same(a, b):
    return bits(a) == bits(b)


def tv_same(t, u):
    return same(t[0], u[0]) and same(t[1], u[1])


def show(t):
    return '(%s %s)' % (t[0].hex(), t[1].hex())


# ======================================================================================================================
# Truth-value semantics, written from PeTTaChainer tv_formulas.metta (image copy, sha256 47cc63d8...). MeTTa integer
# literals (1, 800, 2) combine with floats as IEEE doubles, which is what Python float arithmetic does; every expression
# keeps the MeTTa nesting, so the rounding sequence is the reference's.
# ======================================================================================================================
def ideal_clip(s):                                   # tv_formulas.metta L17-18
    return max(0.000001, min(0.999999, s))


def confidence_to_count(conf):                       # L20-21: (/ (* $conf 800) (- 1 (min-atom ($conf 0.9999))))
    return (conf * 800) / (1 - min(conf, 0.9999))


def count_confidence(n):                             # L23-27: (/ $n (+ $n (evidence-confidence-k))), k = 800.0
    return n / (n + 800.0)


def ideal_var(s, c):                                 # L29-31
    cs = ideal_clip(s)
    return (cs * (1.0 - cs)) / (confidence_to_count(c) + 1.0)


def ideal_conf_from_var(s, var):                     # L36-45
    if var <= 0.0:
        return 0.9999
    cs = ideal_clip(s)
    maxvar = cs * (1.0 - cs)
    v = min(var, maxvar)
    nb = (maxvar / v) - 1.0
    return max(0.000001, nb / (nb + 800.0))


def ideal_mp_confidence(a_s, a_c, bs_a, bc_a, bs_na, bc_na):   # L47-60
    va = ideal_var(bs_a, bc_a)
    vna = ideal_var(bs_na, bc_na)
    vz = ideal_var(a_s, a_c)
    sb = (bs_a * a_s) + (bs_na * (1.0 - a_s))
    var_sb = ((a_s * a_s) * va) + ((((1.0 - a_s) * (1.0 - a_s)) * vna)
                                   + ((((bs_a - bs_na) * (bs_a - bs_na)) * vz) + (vz * (va + vna))))
    return ideal_conf_from_var(sb, var_sb)


def ctv_modus_ponens(a, ctv):                        # L62-69 (STV premise, CTV (pos neg))
    (a_s, a_c), ((ps, pc), (ns, nc)) = a, ctv
    return ((ps * a_s) + (ns * (1 - a_s)), ideal_mp_confidence(a_s, a_c, ps, pc, ns, nc))


def ideal_prod_confidence(s1, v1, s2, v2, sb):       # L78-83
    var_sb = (v1 * v2) + ((v1 * (s2 * s2)) + ((s1 * s1) * v2))
    return ideal_conf_from_var(sb, var_sb)


def and_formula(i, a):                               # L88-93; returns (tv, zero-confidence branch taken)
    si, ci = i
    sa, ca = a
    zero = (ci <= 0.0) or (ca <= 0.0)
    conf = 0.0 if zero else ideal_prod_confidence(si, ideal_var(si, ci), sa, ideal_var(sa, ca), si * sa)
    return (si * sa, conf), zero


def or_formula(i, a):                                # L95-106 (or-stv-fields)
    si, ci = i
    sa, ca = a
    zero = (ci <= 0.0) or (ca <= 0.0)
    s = (si + sa) - (si * sa)
    conf = 0.0 if zero else ideal_prod_confidence(1.0 - si, ideal_var(si, ci), 1.0 - sa, ideal_var(sa, ca),
                                                   (si + sa) - (si * sa))
    return (s, conf), zero


def and_marginal_projection(t):                      # L120-123
    sab, cab = t
    return (sab, count_confidence(sab * confidence_to_count(cab)))


def or_projection(e, d):                             # L129-144; returns (tv, d.s >= 1 branch, zero-confidence branch)
    se, ce = e
    sd, cd = d
    if sd >= 1.0:
        return (0.0, 0.0), True, False
    den = 1.0 - sd
    su = min(1.0, max(0.0, (se - sd) / den))
    ve = ideal_var(se, ce)
    vd = ideal_var(sd, cd)
    den2 = den * den
    slope_d = (1.0 - se) / den2
    vu = (ve / den2) + ((slope_d * slope_d) * vd)
    zero = (ce <= 0.0) or (cd <= 0.0)
    return (su, 0.0 if zero else ideal_conf_from_var(su, vu)), False, zero


def not_formula(t):                                  # L153-154
    return (1 - t[0], t[1])


def inversion_consistency(sa, sb, sab):              # L156-170
    if sa <= 0.0:
        return False
    if sb <= 0.0:
        return False
    smallest = max(0.0, ((sa + sb) - 1.0) / sa)      # L156-158
    largest = min(1.0, sb / sa)                      # L160-162
    return (smallest <= sab) and (sab <= largest)


def base_rate_fold(members):                         # L172-182: BaseRateAcc from (BaseRateEvidence 0.0 0.0), BaseRateTv
    wsum, csum = 0.0, 0.0
    for s, c in members:
        wsum, csum = wsum + (s * c), csum + c
    if csum <= 0.0:
        return None, False                           # no-evidence
    return (wsum / csum, count_confidence(csum)), True


def negative_branch_strength(sa, sb, sb_a):          # L224-227
    if sa >= 1.0:
        return sb, True
    return max(0.0, min(1.0, (sb - (sa * sb_a)) / (1.0 - sa))), False


def heuristic_negative_branch(atv, btv, itv):        # L229-234
    (sa, ca), (sb, cb), (sb_a, cb_a) = atv, btv, itv
    strength, full = negative_branch_strength(sa, sb, sb_a)
    return (strength, 0.25 * min(ca, min(cb, cb_a))), full


def implication_ctv(atv, btv, itv):                  # L243-256 (STV implication case; no-evidence inputs arrive as (0 0),
    neg, full = heuristic_negative_branch(atv, btv, itv)   #  normalize-stv L236-239)
    return (itv, neg), full


def ideal_ratio_var(p, vp, sa, vsa, q, vq):          # L293-301
    d1 = sa / q
    d2 = p / q
    d3 = (p * sa) / (q * q)
    return ((d1 * d1) * vp) + (((d2 * d2) * vsa) + ((d3 * d3) * vq))


def ctv_inversion(a, b, ctv):                        # L284-326; returns (ctv or None for (empty), facts of the branches)
    sa, ca = a
    sb, cb = b
    (sb_a, cb_a), _neg = ctv
    facts = {'inv.b_degenerate': (sb <= 0.0) or (sb >= 1.0), 'inv.a_positive': sa > 0.0}
    if facts['inv.b_degenerate']:
        facts['inv.consistent'] = True
        return ((0.0, 0.0), (0.0, 0.0)), facts
    ok = inversion_consistency(sa, sb, sb_a) if sa > 0.0 else True
    facts['inv.consistent'] = ok
    if not ok:
        return None, facts
    va = ideal_var(sb_a, cb_a)
    vsa = ideal_var(sa, ca)
    vsb = ideal_var(sb, cb)
    s_pos = min(1.0, (sb_a * sa) / sb)
    s_neg = min(1.0, ((1.0 - sb_a) * sa) / (1.0 - sb))
    pos = (s_pos, ideal_conf_from_var(s_pos, ideal_ratio_var(sb_a, va, sa, vsa, sb, vsb)))
    neg = (s_neg, ideal_conf_from_var(s_neg, ideal_ratio_var(1.0 - sb_a, va, sa, vsa, 1.0 - sb, vsb)))
    return (pos, neg), facts


def merge_stv_fields(m1, conf1, m2, conf2):          # L335-344 (revision: mergetvs / merge-stvs)
    count1 = confidence_to_count(conf1)
    count2 = confidence_to_count(conf2)
    c = count1 + count2
    if c <= 0.0:
        return ((m1 + m2) / 2, 0.0), True
    return (((m1 * count1) + (m2 * count2)) / c, c / (c + 800)), False


# ======================================================================================================================
# DAG ops -> the reference semantics above (op letters as documented in the pack's DAG format; meaning from the chainer)
#   L  fact leaf (the TV the KB stores)            A  conjunction: AndFormula left fold from the first premise
#   B  explicit Or: OrFormula left fold            (compile.metta append-premise-bundle, L992-1010)
#   O  existential: FoldAll over the witnesses with init (STV 0.0 1.0) and OrFormula (compile.metta L1042-1060)
#   M  CTVModusPonensFormula with the rule's CTV   C  ImplicationCTVFormula (base rates a b, implication i), then MP
#   V  CTVInversionFormula (a b, CTV), then MP     W  ImplicationCTVFormula, then CTVInversionFormula, then MP
#   U  as V with a, b = the TVs of children 2, 3 (P9 base-rate folds)
#   F  BaseRateAcc / BaseRateTv fold over the members in the certified order (tv_formulas L172-182)
#   J  AndMarginalProjection   G  NotFormula   P  OrProjection (ExistentialResidualFormula, L146-151)
#   R  revision: merge-stv-fields left fold over the proofs (chainer_utils.metta revision-merge-tv, RevisionMergeProof)
#   X  the most confident proof (strictly greater confidence replaces; the first proof wins ties)
# ======================================================================================================================
N_PARAMS = {'L': 2, 'M': 4, 'C': 6, 'V': 8, 'W': 6, 'U': 4, 'A': 0, 'B': 0, 'O': 0, 'R': 0, 'X': 0, 'F': 0,
            'J': 0, 'G': 0, 'P': 0}


def required_side(op):
    """the side conditions a node of this op relies on (names)"""
    req = []
    if op != 'L':
        req.append('children.nonempty')
    if op in ('A', 'B', 'O'):
        req.append('fold.zero_conf_step')
    if op == 'R':
        req.append('rev.zero_count_step')
    if op == 'X':
        req.append('max.choice')
    if op in ('C', 'W'):
        req.append('hneg.a_full')
    if op in ('V', 'W', 'U'):
        req += ['inv.b_degenerate', 'inv.a_positive', 'inv.consistent']
    if op == 'F':
        req += ['fold.csum_positive', 'fold.order_free']
    if op == 'P':
        req += ['orproj.d_full', 'orproj.zero_conf']
    return req


def evaluate(node, val, mode='propagate'):
    """node: the certified record; val: child id -> (tv or None for empty). Returns (tv or None, side facts).
    mode: propagate (P4A default: no proof propagates through M C V W U, X and R skip empty proofs), reject (P3A's
    strict semantics: any empty child of an interior node other than G/J is EMPTY_CHILD), skip (P3B's diagnostic)."""
    op, ch, p = node['op'], node['ch'], [fx(x) for x in node['p']]
    kids = [val[child] for child in ch]
    side = {}
    if op != 'L':
        side['children.nonempty'] = [k is not None for k in kids]
    skip_empty = mode in ('skip', 'propagate')
    if op in ('G', 'J'):
        if kids[0] is None:
            return None, side
    elif mode == 'propagate' and op in ('X', 'R') and all(k is None for k in kids):
        # p4a: no proof among the proofs of the atom: no proof (no choice, no revision step)
        if op == 'X':
            side['max.choice'] = -1
        else:
            side['rev.zero_count_step'] = []
        return None, side
    elif mode == 'propagate' and op in ('M', 'C', 'V', 'W', 'U') and any(k is None for k in kids):
        # p4a: a rule over a premise that has no proof produces nothing (pln_kernel4); the facts that depend only on
        # the node's constants are still recomputed and compared
        if op == 'C':
            side['hneg.a_full'] = implication_ctv((p[0], p[1]), (p[2], p[3]), (p[4], p[5]))[1]
        if op in ('V', 'W'):
            rate_a, rate_b = (p[0], p[1]), (p[2], p[3])
            implication = implication_ctv(rate_a, rate_b, (p[4], p[5]))[0] if op == 'W' else ((p[4], p[5]), (p[6], p[7]))
            side.update(ctv_inversion(rate_a, rate_b, implication)[1])
            if op == 'W':
                side['hneg.a_full'] = implication_ctv(rate_a, rate_b, (p[4], p[5]))[1]
        return None, side
    elif skip_empty and op in ('X', 'R'):
        # p3b (--empty-proofs skip, diagnostic for non-native packs such as w2; the router keeps the default, reject):
        # X and R fold over the proofs of one atom; an empty child (an inversion found inconsistent) is no proof
        # (CTVInversionFormula gives (empty), so the rule produces nothing): it is skipped; no proof at all = empty
        kids = [k for k in kids if k is not None]
        if not kids:
            return None, side
    elif mode == 'skip' and op in ('V', 'W') and kids[0] is None:
        # p3b: the inversion's consistency depends only on its constants; if it is inconsistent the node is empty and the
        # premise is never used (CTVInversionFormula -> (empty) before modus ponens), so an empty premise is not an error
        rate_a, rate_b = (p[0], p[1]), (p[2], p[3])
        implication = implication_ctv(rate_a, rate_b, (p[4], p[5]))[0] if op == 'W' else ((p[4], p[5]), (p[6], p[7]))
        inv, facts = ctv_inversion(rate_a, rate_b, implication)
        if inv is not None:
            raise Reject('EMPTY_CHILD', 'node %s' % node['id'], 'op %s: consistent inversion over an empty premise' % op)
        side.update(facts)
        if op == 'W':
            side['hneg.a_full'] = implication_ctv(rate_a, rate_b, (p[4], p[5]))[1]
        return None, side
    elif op != 'L' and any(k is None for k in kids):
        raise Reject('EMPTY_CHILD', 'node %s' % node['id'],
                     'op %s has an empty child: the reference semantics gives no value for it' % op)
    if op == 'L':
        return (p[0], p[1]), side
    if op in ('A', 'B'):
        f = and_formula if op == 'A' else or_formula
        acc, steps = kids[0], []
        for k in kids[1:]:
            acc, z = f(acc, k)
            steps.append(z)
        side['fold.zero_conf_step'] = steps
        return acc, side
    if op == 'O':
        acc, steps = (0.0, 1.0), []
        for k in kids:
            acc, z = or_formula(acc, k)
            steps.append(z)
        side['fold.zero_conf_step'] = steps
        return acc, side
    if op == 'R':
        acc, steps = kids[0], []
        for k in kids[1:]:
            acc, z = merge_stv_fields(acc[0], acc[1], k[0], k[1])
            steps.append(z)
        side['rev.zero_count_step'] = steps
        return acc, side
    if op == 'X':                                    # max.choice: the position among the non-empty children
        best, choice = kids[0], 0
        for j, k in enumerate(kids[1:], 1):
            if k[1] > best[1]:
                best, choice = k, j
        side['max.choice'] = choice
        return best, side
    if op == 'M':
        return ctv_modus_ponens(kids[0], ((p[0], p[1]), (p[2], p[3]))), side
    if op == 'C':
        c, full = implication_ctv((p[0], p[1]), (p[2], p[3]), (p[4], p[5]))
        side['hneg.a_full'] = full
        return ctv_modus_ponens(kids[0], c), side
    if op in ('V', 'W', 'U'):
        # the base rates of the premise and the conclusion: constants of V and W, the two fold children of U
        rate_a, rate_b = (kids[1], kids[2]) if op == 'U' else ((p[0], p[1]), (p[2], p[3]))
        if op == 'W':                                # an STV implication: its CTV comes from ImplicationCTVFormula
            implication, side['hneg.a_full'] = implication_ctv(rate_a, rate_b, (p[4], p[5]))
        else:                                        # a CTV constant: V after its two rates, U first
            implication = ((p[4], p[5]), (p[6], p[7])) if op == 'V' else ((p[0], p[1]), (p[2], p[3]))
        inv, facts = ctv_inversion(rate_a, rate_b, implication)
        side.update(facts)
        if inv is None:
            return None, side
        return ctv_modus_ponens(kids[0], inv), side
    if op == 'F':
        tv, pos = base_rate_fold(kids)
        side['fold.csum_positive'] = pos
        side['fold.order_free'] = order_free(kids)
        return tv, side
    if op == 'J':
        return and_marginal_projection(kids[0]), side
    if op == 'G':
        return not_formula(kids[0]), side
    if op == 'P':
        tv, dfull, zero = or_projection(kids[0], kids[1])
        side['orproj.d_full'] = dfull
        side['orproj.zero_conf'] = bool(zero)
        return tv, side
    raise Reject('SCHEMA_INVALID', 'node %s' % node['id'], 'unknown op %r' % op)


def order_free(members, cap=200000):
    """Do the fold's two running sums (BaseRateAcc: wsum += s*c, csum += c) end on the same bits in every order of its
    members? (the P9 side condition, proven here anew from the certified members)
    1) no rounding at all: every term is an integer multiple of a power of two (float.as_integer_ratio gives n / 2^k);
       scaled to the finest of them, the terms are integers, and if their absolute values add up to less than 2^53,
       every partial sum in every order is such an integer below 2^53, a double computed exactly, so all orders agree.
    2) otherwise, search the orders: depth first over (members left, sums so far), each distinct state once; the fold
       is order-free iff every complete order ends in one state. Gives up (False) beyond cap states."""
    terms = [(s * c, c) for s, c in members]
    if len(terms) <= 1:
        return True
    unrounded = 0
    for col in (0, 1):
        ratios = [t[col].as_integer_ratio() for t in terms]
        finest = max(d for _n, d in ratios)
        total = sum(abs(n) * (finest // d) for n, d in ratios)
        if total < (1 << 53):
            unrounded += 1
    if unrounded == 2:
        return True
    kinds = sorted(set(terms))
    left0 = tuple(terms.count(t) for t in kinds)
    ends, visited, todo = set(), set(), [(left0, 0.0, 0.0)]
    while todo:
        left, w, c = todo.pop()
        if (left, w, c) in visited:
            continue
        visited.add((left, w, c))
        if len(visited) > cap:
            return False
        if sum(left) == 0:
            ends.add((w, c))
            if len(ends) > 1:
                return False
            continue
        for k, cnt in enumerate(left):
            if cnt:
                tw, tc = kinds[k]
                todo.append((left[:k] + (cnt - 1,) + left[k + 1:], w + tw, c + tc))
    return len(ends) == 1


# ---------------------------------------------------------------- data files (read as data)
def parse_dag(path):
    """kb.dag: 'N n', node lines 'OP id ...', query lines 'Q qi k roots..'. Returns nodes {id: (op, ch, params)}, queries"""
    nodes, queries = {}, {}
    with open(path) as f:
        for line in f:
            t = line.split()
            if not t or t[0] == 'N':
                continue
            if t[0] == 'Q':
                queries[int(t[1])] = list(map(int, t[3:3 + int(t[2])]))
                continue
            op, i, rest = t[0], int(t[1]), t[2:]
            nfixed = {'L': 0, 'M': 1, 'C': 1, 'V': 1, 'W': 1, 'U': 3, 'P': 2}.get(op)
            if nfixed is None:                       # a fold: its child count first, then the children, no constants
                count = int(rest[0])
                children, consts = rest[1:1 + count], []
            else:                                    # a fixed number of children, then the constants
                children, consts = rest[:nfixed], rest[nfixed:]
            nodes[i] = (op, list(map(int, children)), list(map(float, consts)))
    return nodes, queries


def parse_map(path):
    """kb.map: 'id LABEL' per node ('LABEL = STATEMENT' for a stated node), 'Q qi kb stmt exp ...' per query"""
    labels, queries = {}, {}
    with open(path) as f:
        for line in f:
            line = line.rstrip('\n')
            if line.startswith('Q '):
                head = line.split(' exp ', 1)[0]
                parts = head.split(' ', 3)
                if len(parts) == 4:
                    queries[int(parts[1])] = (parts[2], parts[3])
                continue
            first, _, rest = line.partition(' ')
            if first.isdigit():
                labels[int(first)] = rest
    return labels, queries


def label_class(label):
    """the registry's CLASS of a node label: 'cpu-foldall' for a P7 FoldAll leaf, else the label's first token"""
    if '= (foldall-cpu' in label:
        return 'cpu-foldall'
    return label.split(' ', 1)[0] if label else ''


def parse_registry(path):
    """registry.txt, as data: 'rule OP CLASS KIND SCOPE why..' rows, numbered in file order, and 'fold SELECT KIND ORDER
    ORDER_SRC why..' rows (the header of registry.txt defines them: the first matching rule row is a node's rule)"""
    table, fold_rows = [], {}
    with open(path) as f:
        for raw in f:
            head, *fields = raw.split() or ['#']
            if head == 'rule' and len(fields) >= 4:
                table.append(dict(zip(('op', 'cls', 'kind', 'scope'), fields[:4]), row=len(table)))
            elif head == 'fold' and len(fields) >= 4:
                fold_rows[fields[0]] = dict(zip(('kind', 'order', 'order_src'), fields[1:4]))
    return table, fold_rows


def rule_for(table, op, cls):
    """the node's registry row: the lowest-numbered row for its op whose CLASS is the wildcard or its label class"""
    candidates = [row for row in table if row['op'] == op and row['cls'] in ('*', cls)]
    return min(candidates, key=lambda row: row['row']) if candidates else None


def rule_id(row):
    return f"rule#{row['row']}:{row['op']}:{row['cls']}:{row['kind']}"


def meet(scopes):
    """pack/answer scope: unknown if any entry is unknown, closed if any is closed, any if there is an entry and all
    are any; an empty pack is 'vacuous' (it proves nothing, so it does not license reuse in an open context)"""
    scopes = list(scopes)
    if not scopes:
        return 'vacuous'
    if 'unknown' in scopes:
        return 'unknown'
    if 'closed' in scopes:
        return 'closed'
    if all(s == 'any' for s in scopes):
        return 'any'
    return 'unknown'


# ---------------------------------------------------------------- the check
def need(d, keys, where):
    if not isinstance(d, dict):
        raise Reject('SCHEMA_INVALID', where, 'not an object')
    for k in keys:
        if k not in d:
            raise Reject('SCHEMA_INVALID', where, 'missing field %s' % k)


def aw(a):
    return 'answer q%s/%s' % (a['qi'], a['j'])


PHASES = {}


def phase(name, t):
    PHASES[name] = PHASES.get(name, 0.0) + (time.perf_counter() - t) * 1000.0
    return time.perf_counter()


def check(cert, ctx):
    tp = time.perf_counter()
    refs = ctx.get('refs')
    if refs is None:   # p4a: a full-closure pack is checked against the full-closure oracle, never the chainer
        fc = isinstance(cert, dict) and isinstance(cert.get('pack'), dict) and cert['pack'].get('contract') in FULL_CLOSURE
        refs = 'served,oracle' if fc else 'served,chainer'
    if isinstance(refs, str):
        refs = () if refs == 'none' or ctx.get('standalone') else tuple(x for x in refs.split(',') if x)
    if any(x not in ('served', 'chainer', 'oracle') for x in refs):
        raise Reject('SCHEMA_INVALID', 'argv', 'unknown reference kind in %r' % (refs,))
    ctx['refs'] = refs
    if not ctx.get('standalone'):
        for key in ('dag', 'map', 'registry', 'tvlib'):
            if not ctx.get(key):
                raise Reject('CONTEXT_MISSING', key, 'the binding checks need the pack files (or run with --standalone)')
    if not isinstance(cert, dict) or cert.get('cert') != CERT_VERSION:
        raise Reject('SCHEMA_INVALID', 'cert', 'not a %s certificate' % CERT_VERSION)
    need(cert, ('pack', 'answers', 'self'), 'cert')
    pack, answers = cert['pack'], cert['answers']
    need(pack, ('signature', 'sig_hash', 'contract', 'weight', 'scope', 'rules', 'folds', 'metric', 'eps', 'residual',
                'deps', 'answers_hash', 'context'), 'pack')
    for a in answers:
        need(a, ('qi', 'kb', 'stmt', 'root', 'j', 'nodes', 'tv', 'scope', 'pack_sig', 'self', 'query_roots', 'empty'),
             'answer')
        for n in a['nodes']:
            need(n, ('id', 'op', 'ch', 'p', 'tv', 'empty', 'label_class', 'rule_id', 'scope'), 'node')

    # 1. self hashes (the record binds its own content: fold orders, side conditions, values, scopes)
    for a in answers:
        if h(without(a, 'self')) != a['self']:
            raise Reject('SELF_HASH_MISMATCH', aw(a), 'record hash differs')
    if h([a['self'] for a in answers]) != pack['answers_hash']:
        raise Reject('SELF_HASH_MISMATCH', 'pack', 'answers_hash differs from the answers')
    if h(without(cert, 'self')) != cert['self']:
        raise Reject('SELF_HASH_MISMATCH', 'cert', 'certificate hash differs')

    tp = phase('selfhash', tp)
    # 2. signature: static parameters and dynamic binders, bound into every answer
    sig = pack['signature']
    need(sig, ('static', 'dyn', 'sig', 'binders'), 'signature')
    if h(sig) != pack['sig_hash']:
        raise Reject('SIG_HASH_MISMATCH', 'pack', 'sig_hash != hash(signature)')
    for a in answers:
        if a['pack_sig'] != pack['sig_hash']:
            raise Reject('SIG_HASH_MISMATCH', aw(a), 'answer bound to another pack')
        if [a['qi'], a['kb'], a['stmt']] not in sig['binders']:
            raise Reject('SIG_HASH_MISMATCH', aw(a), 'query not among the binders')
    deps = pack['deps']
    st = sig['static']
    if 'decl' in st and st['decl'] != hashlib.sha256((str(deps.get('registry')) + '\n' + str(deps.get('override'))).encode()).hexdigest():
        raise Reject('SIG_HASH_MISMATCH', 'signature.static.decl', 'decl component != sha(registry, override) of deps')
    if 'tvlib' in st and st['tvlib'] != deps.get('tv_formulas.metta'):
        raise Reject('SIG_HASH_MISMATCH', 'signature.static.tvlib', 'tvlib component != deps tv_formulas.metta')
    if ctx.get('manifest'):
        with open(ctx['manifest']) as f:
            man = json.load(f)
        if man.get('components') != st or man.get('dyn') != sig['dyn'] or man.get('sig') != sig['sig']:
            raise Reject('SIG_HASH_MISMATCH', 'manifest', 'the pack manifest (key) differs from the certified signature')

    # 3. dependency and residual hashes against the files of this context
    for name, key in (('kb.dag', 'dag'), ('kb.map', 'map'), ('decl.json', 'decl'), ('manifest.json', 'manifest'),
                      ('registry', 'registry'), ('override', 'override'), ('tv_formulas.metta', 'tvlib')):
        if ctx.get(key) is not None or (key == 'override' and ctx.get('registry')):
            got = file_sha(ctx.get(key))
            if deps.get(name) != got:
                raise Reject('DEP_HASH_MISMATCH', name, 'certified %s.. file %s..' % (str(deps.get(name))[:12], got[:12]))
    res = pack['residual']
    for name, key in (('replay', 'replay'), ('served_out', 'served_out')):
        if ctx.get(key) and res.get(name) is not None and res[name] != file_sha(ctx[key]):
            raise Reject('RESIDUAL_MISMATCH', name, 'residual hash differs from the file')

    tp = phase('sig_deps', tp)
    # 4. metric and error bound: exact packs carry eps = 0 under bit-exact float64
    interval = pack['metric'] == P4A_METRIC
    if interval:   # p4a: eps > 0 only under the declared interval observation
        if pack['contract'] != 'observation:full-closure-interval' or not isinstance(pack['eps'], dict) or set(pack['eps']) != {'s', 'c'}:
            raise Reject('METRIC_INVALID', 'pack', 'interval metric needs contract observation:full-closure-interval and eps {s, c}')
        for k in ('s', 'c'):
            e = fx(pack['eps'][k])
            if not (0.0 < e <= 1.0):
                raise Reject('METRIC_INVALID', 'pack', 'eps %s = %r outside (0, 1]' % (k, e))
    elif pack['metric'] != EXACT_METRIC or pack['eps'] != 0:
        raise Reject('METRIC_INVALID', 'pack', 'metric %r eps %r: only exact (eps 0) certificates are defined' % (pack['metric'], pack['eps']))
    if pack['contract'] == 'observation:full-closure-interval' and not interval:
        raise Reject('METRIC_INVALID', 'pack', 'an interval contract with an exact metric')

    # 5. rule IDs: every node's rule is the registry row its op and label class select
    rules = folds_reg = None
    if ctx.get('registry'):
        rules, folds_reg = parse_registry(ctx['registry'])
        by_id = {rule_id(row): row for row in rules}
        for a in answers:
            for n in a['nodes']:
                row = rule_for(rules, n['op'], n['label_class'])
                want = rule_id(row) if row else f"unregistered:{n['op']}:{n['label_class']}"
                if n['rule_id'] != want:
                    raise Reject('RULE_ID_MISMATCH', 'q%s node %s' % (a['qi'], n['id']), 'certified %s, registry gives %s' % (n['rule_id'], want))
        for pr in pack['rules']:
            if pr['rule_id'] not in by_id and not pr['rule_id'].startswith('unregistered:'):
                raise Reject('RULE_ID_MISMATCH', 'pack rules', 'unknown rule id %s' % pr['rule_id'])

    # 6. scope: each rule's certified scope is its registry scope; answer and pack scopes are the meets; the
    #    requested context must be covered (closed: closed/any/vacuous; open: any only)
    if rules is not None:
        by_id = {rule_id(row): row for row in rules}
        for a in answers:
            for n in a['nodes']:
                row = by_id.get(n['rule_id'])
                want = row['scope'] if row else 'unknown'
                if n['scope'] != want:
                    raise Reject('SCOPE_VIOLATION', 'q%s node %s' % (a['qi'], n['id']), 'certified scope %s, rule %s has %s' % (n['scope'], n['rule_id'], want))
        for pr in pack['rules']:
            row = by_id.get(pr['rule_id'])
            if row and pr['scope'] != row['scope']:
                raise Reject('SCOPE_VIOLATION', 'pack rule ' + pr['rule_id'], f"certified scope {pr['scope']}, registry {row['scope']}")
        for fd in pack['folds']:
            if fd.get('select') in folds_reg and fd.get('scope') != 'closed':
                raise Reject('SCOPE_VIOLATION', 'pack fold %s' % fd.get('node'), 'a fold over this KB is closed, certified %s' % fd.get('scope'))
    for a in answers:
        sc = meet([n['scope'] for n in a['nodes']] + [n['fold']['scope'] for n in a['nodes'] if n.get('fold') and 'scope' in n['fold']])
        if a['scope'] != sc:
            raise Reject('SCOPE_VIOLATION', aw(a), 'certified scope %s, meet of its rules %s' % (a['scope'], sc))
    psc = meet([entry['scope'] for entry in pack['rules']] + [entry['scope'] for entry in pack['folds']])
    if pack['scope'] != psc:
        raise Reject('SCOPE_VIOLATION', 'pack', 'certified scope %s, meet of its rules and folds %s' % (pack['scope'], psc))
    if pack['scope'] == 'vacuous' and answers:
        raise Reject('SCOPE_VIOLATION', 'pack', 'vacuous scope on a pack with answers')
    if ctx.get('decl') and os.path.exists(ctx['decl']):
        with open(ctx['decl']) as f:
            decl = json.load(f)
        if decl.get('scope') != pack['scope'] or decl.get('contract') != pack['contract'] or decl.get('weight') != pack['weight']:
            raise Reject('SCOPE_VIOLATION', 'decl.json', 'certified scope/contract/weight differ from the pack declaration')
        if interval or 'p4a' in decl:   # p4a: the budget is the declaration's (it is part of the key), not the certificate's
            de = decl.get('p4a') or {}

            def tok(t):
                try:
                    return float.fromhex(t) if str(t).lstrip('+-').lower().startswith('0x') else float(t)
                except (TypeError, ValueError):
                    return None
            if not interval or any(tok(de.get('eps_' + k)) is None or tok(de.get('eps_' + k)) != fx(pack['eps'][k]) for k in ('s', 'c')):
                raise Reject('EPS_MISMATCH', 'decl.json', 'certified eps %r, declared %r' % (pack['eps'], de))
    elif interval and not ctx.get('standalone'):
        raise Reject('CONTEXT_MISSING', 'decl', 'an interval certificate is checked against its declaration (decl.json)')
    context_use = ctx.get('use') or pack['context'].get('use', 'closed')
    if context_use != 'closed' and context_use != 'open':
        raise Reject('SCOPE_VIOLATION', 'context', 'unknown use %r' % context_use)
    if pack['scope'] == 'unknown':
        raise Reject('SCOPE_VIOLATION', 'pack', 'unknown scope is refused in every context')
    if context_use == 'open':
        if pack['scope'] != 'any':
            raise Reject('SCOPE_VIOLATION', 'context', 'open reuse needs scope any, the pack is %s' % pack['scope'])
        for a in answers:
            if a['scope'] != 'any':
                raise Reject('SCOPE_VIOLATION', aw(a), 'open reuse needs scope any, the answer is %s' % a['scope'])

    tp = phase('rules_scope', tp)
    # 7. binding to the pack's DAG and fold order: every DAG node of the certificate equals its kb.dag line (op,
    #    constants) and its children are the DAG's children in the DAG's order (the order of every fold is part of the
    #    witness); folds with an order rule (P9, KB order) are also checked against it from the certified data alone
    if ctx.get('dag'):
        dag, dq = parse_dag(ctx['dag'])
        labels = mq = None
        if ctx.get('map'):
            labels, mq = parse_map(ctx['map'])
        for a in answers:
            if a['qi'] not in dq:
                raise Reject('DAG_MISMATCH', aw(a), 'no such query in the DAG')
            if [root for root, _flag in a['query_roots']] != dq[a['qi']]:
                raise Reject('ANSWER_LIST_MISMATCH', aw(a), 'certified roots != DAG query roots')
            if mq is not None and mq.get(a['qi']) != (a['kb'], a['stmt']):
                raise Reject('DAG_MISMATCH', aw(a), 'certified (kb, stmt) != map')
            for n in a['nodes']:
                if not isinstance(n['id'], int):
                    continue
                if n['id'] not in dag:
                    raise Reject('DAG_MISMATCH', 'node %s' % n['id'], 'not in the DAG')
                op, ch, prm = dag[n['id']]
                if op != n['op'] or len(prm) != len(n['p']) or any(not same(x, fx(y)) for x, y in zip(prm, n['p'])):
                    raise Reject('DAG_MISMATCH', 'node %s' % n['id'], 'op or constants differ from kb.dag')
                if ch != n['ch']:
                    if sorted(ch) == sorted(n['ch']):
                        raise Reject('FOLD_ORDER', 'q%s node %s' % (a['qi'], n['id']), 'children %s, the DAG order is %s' % (n['ch'], ch))
                    raise Reject('DAG_MISMATCH', 'node %s' % n['id'], 'children differ from kb.dag')
                if labels is not None and label_class(labels.get(n['id'], '')) != n['label_class']:
                    raise Reject('DAG_MISMATCH', 'node %s' % n['id'], 'label class differs from kb.map')
    for a in answers:
        byid = {n['id']: n for n in a['nodes']}
        for n in a['nodes']:
            if n['op'] == 'F' and not n.get('fold'):
                raise Reject('FOLD_ORDER', 'q%s node %s' % (a['qi'], n['id']), 'a P9 fold without its order witness')
            if n.get('fold'):
                fold_order_rule(n, byid, 'q%s node %s' % (a['qi'], n['id']))

    tp = phase('dag_order', tp)
    # 7b. coverage (P3B): the native queries come from the replay file (or every DAG query), never from the certificate
    if not ctx.get('standalone'):
        coverage(cert, ctx)
    tp = phase('coverage', tp)
    # 8 + 9. recompute every node in the certified order from the leaves: side conditions (present, and equal to the
    #    recomputed branch), then the value (bit-exact against the certified witness), then the answer
    nn = 0
    if interval:   # p4a: interval answers are recomputed by p4a_check (needs the DAG: structural emptiness, influence)
        if not ctx.get('dag'):
            raise Reject('CONTEXT_MISSING', 'dag', 'interval answers need kb.dag (pruned sub-DAGs are not in the certificate)')
        dagn = parse_dag(ctx['dag'])[0]
        if any(a.get('p4a', {}).get('nprune', 0) for a in answers) and pack['weight'] not in ('counting', 'bool'):
            raise Reject('MASS_DOMAIN', 'pack', 'mass-based pruning needs a nonnegative weight domain, the pack is %s' % pack['weight'])
        for a in answers:
            nn += p4a_check(a, pack, dagn, ctx)
    for a in (answers if not interval else []):
        where = aw(a)
        val = {}
        for n in a['nodes']:
            nn += 1
            for c in n['ch']:
                if c not in val:
                    raise Reject('SCHEMA_INVALID', '%s node %s' % (where, n['id']), 'child %s not certified before its parent' % c)
            if len(n['p']) != N_PARAMS.get(n['op'], -1):
                raise Reject('SCHEMA_INVALID', '%s node %s' % (where, n['id']), 'op %s with %d constants' % (n['op'], len(n['p'])))
            req = required_side(n['op'])
            side = n.get('side', {})
            for name in req:
                if name not in side:
                    raise Reject('SIDE_CONDITION_MISSING', '%s node %s' % (where, n['id']), '%s (op %s)' % (name, n['op']))
            tv, got = evaluate(n, val, ctx.get('empty_proofs') or 'propagate')
            for name in req:
                if name in got and got[name] != side[name]:
                    raise Reject('SIDE_CONDITION_FALSE', '%s node %s' % (where, n['id']), '%s certified %r, recomputed %r' % (name, side[name], got[name]))
            for slot, src in (n.get('param_src') or {}).items():   # a constant that a certified fold produced (baked at export)
                i0 = {'a': 0, 'b': 2}[slot]
                fv = val.get(src)
                if fv is None or not (same(fv[0], fx(n['p'][i0])) and same(fv[1], fx(n['p'][i0 + 1]))):
                    raise Reject('TV_MISMATCH', '%s node %s' % (where, n['id']), 'baked constant %s != its certified fold %s' % (slot, src))
            if (tv is None) != bool(n['empty']):
                raise Reject('SIDE_CONDITION_FALSE', '%s node %s' % (where, n['id']), 'certified empty=%s, recomputed %s' % (n['empty'], tv is None))
            if tv is not None and not tv_same(tv, (fx(n['tv'][0]), fx(n['tv'][1]))):
                raise Reject('TV_MISMATCH', '%s node %s' % (where, n['id']), 'recomputed %s, certified %s' % (show(tv), n['tv']))
            val[n['id']] = tv
        if a['root'] not in val:
            raise Reject('SCHEMA_INVALID', where, 'root not among the certified nodes')
        root = val[a['root']]
        if (root is None) != bool(a['empty']):
            raise Reject('ANSWER_LIST_MISMATCH', where, 'root emptiness differs from the certified answer list')
        if root is not None:
            if not tv_same(root, (fx(a['tv'][0]), fx(a['tv'][1]))):
                raise Reject('TV_MISMATCH', where, 'answer recomputed %s, certified %s' % (show(root), a['tv']))
            for src in ('served', 'chainer'):
                ref = a.get(src)
                if ref is None and src in ctx.get('refs', ()):
                    raise Reject('REFERENCE_MISSING', where, 'no %s reference: the comparison is required, not optional' % src)
                if ref and not tv_same(root, (fx(ref['tv'][0]), fx(ref['tv'][1]))):
                    raise Reject('TV_MISMATCH', where, '%s value (%s) %s != recomputed %s' % (src, ref.get('src'), ref['tv'], show(root)))
        flags = a['query_roots']
        if a['root'] not in [r for r, e in flags]:
            raise Reject('ANSWER_LIST_MISMATCH', where, 'root not among the query roots')
        if not a['empty']:
            pos = [i for i, (r, e) in enumerate(flags) if r == a['root'] and not e]
            before = [sum(1 for r, e in flags[:i] if not e) for i in pos]
            if a['j'] not in before:
                raise Reject('ANSWER_LIST_MISMATCH', where, 'answer index %s does not match the non-empty roots %s' % (a['j'], flags))
    # every query root has its record, with the emptiness its record recomputed
    recs = {(a['qi'], a['root']): a for a in answers}
    for a in answers:
        for r, e in a['query_roots']:
            b = recs.get((a['qi'], r))
            if b is None:
                raise Reject('ANSWER_LIST_MISMATCH', 'answer q%s' % a['qi'], 'root %s has no certified record' % r)
            if bool(b['empty']) != bool(e):
                raise Reject('ANSWER_LIST_MISMATCH', 'answer q%s' % a['qi'], 'root %s emptiness flag differs from its record' % r)
    phase('recompute', tp)
    return nn


# ======================================================================================================================
# P4A: interval answers (specification p4a-iv-1, docs/p4a-w2-intervals.md section 4), written for this replayer from
# the specification and tv_formulas.metta: exact rationals for every operation, then the nearest double outward.
# ======================================================================================================================
P4A_K = 32                       # pieces of the strength input for the confidence enclosure
P4A_EPS_S = 2.0 ** -51           # slack of the RN-evaluated strength p*a + n*(1-a) around its real value
P4A_RHO = Fraction(1, 2 ** 48)   # composed-bound slack per MP box node (rounding of its strength enclosure)
P4A_OPS = 'LMCVWX'               # ops whose sub-DAGs may be pruned (constant branches, structural emptiness)


def _lo(q):
    f = float(q)
    return f if Fraction(f) <= q else math.nextafter(f, -math.inf)


def _hi(q):
    f = float(q)
    return f if Fraction(f) >= q else math.nextafter(f, math.inf)


def _q(x):
    return Fraction(x)


def plus_lo(a, b): return _lo(_q(a) + _q(b))
def plus_hi(a, b): return _hi(_q(a) + _q(b))
def minus_lo(a, b): return _lo(_q(a) - _q(b))
def minus_hi(a, b): return _hi(_q(a) - _q(b))
def times_lo(a, b): return 0.0 if a == 0.0 or b == 0.0 else _lo(_q(a) * _q(b))
def times_hi(a, b): return 0.0 if a == 0.0 or b == 0.0 else _hi(_q(a) * _q(b))
def over_lo(a, b): return 0.0 if a == 0.0 else _lo(_q(a) / _q(b))
def over_hi(a, b): return 0.0 if a == 0.0 else _hi(_q(a) / _q(b))


def ivb_clipped_spread(lo, hi):
    """x*(1-x) over x = ideal_clip(s), s in [lo, hi]: [l*(1-h), h*(1-l)] with l, h the clipped ends"""
    l, h = ideal_clip(lo), ideal_clip(hi)
    return times_lo(l, minus_lo(1.0, h)), times_hi(h, minus_hi(1.0, l))


def ivb_count(lo, hi):
    """confidence_to_count over [lo, hi] (increasing in the confidence)"""
    return (over_lo(times_lo(lo, 800.0), minus_hi(1.0, min(lo, 0.9999))),
            over_hi(times_hi(hi, 800.0), minus_lo(1.0, min(hi, 0.9999))))


def ivb_var(s, c):
    x, n = ivb_clipped_spread(*s), ivb_count(*c)
    return over_lo(x[0], plus_hi(n[1], 1.0)), over_hi(x[1], plus_lo(n[0], 1.0))


def ivb_strength(ps, ns, a):
    """(ps*a) + (ns*(1-a)) for a in [a0, a1]: the real affine value at both ends, outward, widened by 2^-51 (the RN
    evaluation of that expression is within 3u + 4u^2 of the real value for ps, ns, a in [0, 1]); clipped to [0, 1]"""
    ends = []
    for x in a:
        ends.append((plus_lo(times_lo(ps, x), times_lo(ns, minus_lo(1.0, x))),
                     plus_hi(times_hi(ps, x), times_hi(ns, minus_hi(1.0, x)))))
    lo = minus_lo(min(e[0] for e in ends), P4A_EPS_S)
    hi = plus_hi(max(e[1] for e in ends), P4A_EPS_S)
    return max(lo, 0.0), min(hi, 1.0)


def ivb_conf_from_var(s, var):
    mv = ivb_clipped_spread(*s)
    if var[1] <= 0.0:
        return 0.9999, 0.9999
    v = (min(var[0], mv[0]), min(var[1], mv[1]))
    if v[0] <= 0.0:
        out = [0.000001, 1.0]
    else:
        n0 = minus_lo(over_lo(mv[0], v[1]), 1.0)
        n1 = minus_hi(over_hi(mv[1], v[0]), 1.0)
        out = [0.000001 if n0 <= 0.0 else max(0.000001, over_lo(n0, plus_hi(n1, 800.0))),
               0.000001 if n1 <= 0.0 else max(0.000001, over_hi(n1, plus_lo(n0, 800.0)))]
    if var[0] <= 0.0:
        out = [min(out[0], 0.9999), max(out[1], 0.9999)]
    return out[0], out[1]


def ivb_mp_conf_piece(a, c, pos, neg):
    """ideal-mp-confidence (L47-60) over a.s in a, a.c in c; the branch variances are the constants' own values"""
    (bsa, bca), (bsn, bcn) = pos, neg
    va, vna = ideal_var(bsa, bca), ideal_var(bsn, bcn)
    vz = ivb_var(a, c)
    sb = ivb_strength(bsa, bsn, a)
    sq = (times_lo(a[0], a[0]), times_hi(a[1], a[1]))
    om = (minus_lo(1.0, a[1]), minus_hi(1.0, a[0]))
    om2 = (times_lo(om[0], om[0]), times_hi(om[1], om[1]))
    d2 = (bsa - bsn) * (bsa - bsn)
    vv = va + vna
    terms_lo = [times_lo(sq[0], va), times_lo(om2[0], vna), times_lo(d2, vz[0]), times_lo(vz[0], vv)]
    terms_hi = [times_hi(sq[1], va), times_hi(om2[1], vna), times_hi(d2, vz[1]), times_hi(vz[1], vv)]
    var = (plus_lo(terms_lo[0], plus_lo(terms_lo[1], plus_lo(terms_lo[2], terms_lo[3]))),
           plus_hi(terms_hi[0], plus_hi(terms_hi[1], plus_hi(terms_hi[2], terms_hi[3]))))
    return ivb_conf_from_var(sb, var)


def ivb_mp_conf(a, c, pos, neg):
    pieces = P4A_K if a[1] > a[0] else 1
    width = a[1] - a[0]
    lo, hi = 2.0, -1.0
    for k in range(pieces):
        x0 = a[0] if k == 0 else min(a[0] + (width * k) / pieces, a[1])
        x1 = a[1] if k == pieces - 1 else min(a[0] + (width * (k + 1)) / pieces, a[1])
        q = ivb_mp_conf_piece((x0, x1), c, pos, neg)
        lo, hi = min(lo, q[0]), max(hi, q[1])
    return lo, hi


def p4a_branches(op, prm):
    """the constant CTV branches of an MP-type DAG node as the reference computes them; None = an inconsistent inversion"""
    if op == 'M':
        return (prm[0], prm[1]), (prm[2], prm[3])
    if op == 'C':
        return implication_ctv((prm[0], prm[1]), (prm[2], prm[3]), (prm[4], prm[5]))[0]
    if op == 'V':
        return ctv_inversion((prm[0], prm[1]), (prm[2], prm[3]), ((prm[4], prm[5]), (prm[6], prm[7])))[0]
    if op == 'W':
        rate_a, rate_b = (prm[0], prm[1]), (prm[2], prm[3])
        return ctv_inversion(rate_a, rate_b, implication_ctv(rate_a, rate_b, (prm[4], prm[5]))[0])[0]
    return None


class P4aDag:
    """kb.dag facts the pruning rule needs: supported sub-DAGs (ops LMCVWX, every constant in [0, 1]) and their
    structural emptiness (an inconsistent inversion, an empty premise, an X with every proof empty)"""

    def __init__(self, dag):
        self.dag, self._sup, self._emp = dag, {}, {}

    def sup(self, v):
        if v not in self._sup:
            op, ch, prm = self.dag[v]
            ok = op in P4A_OPS and all(0.0 <= x <= 1.0 for x in prm)
            self._sup[v] = False
            self._sup[v] = ok and all(self.sup(c) for c in ch)
        return self._sup[v]

    def empty(self, v):
        if v not in self._emp:
            op, ch, prm = self.dag[v]
            if op == 'L':
                e = False
            elif op in ('M', 'C'):
                e = self.empty(ch[0])
            elif op in ('V', 'W'):
                e = p4a_branches(op, prm) is None or self.empty(ch[0])
            elif op == 'X':
                e = all(self.empty(c) for c in ch)
            else:
                e = None
            self._emp[v] = e
        return self._emp[v]


def p4a_check(a, pack, dag, ctx):
    """recompute one interval answer; returns the number of certified nodes"""
    where = aw(a)
    need(a, ('p4a', 'iv'), where)
    info = a['p4a']
    need(info, ('kind', 'k', 'tau', 'mass', 'E_s', 'C', 'nprune'), where + ' p4a')
    eps_s, eps_c = fx(pack['eps']['s']), fx(pack['eps']['c'])
    k = info['k']
    if not (isinstance(k, int) and 0 <= k <= 60) or fx(info['tau']) != (math.ldexp(1.0, -k) if k else 0.0):
        raise Reject('PRUNE_RULE', where, 'tau %r is not the ladder value 2^-%r' % (info['tau'], k))
    tau = Fraction(fx(info['tau']))
    root = a['root']
    if root not in dag:
        raise Reject('DAG_MISMATCH', where, 'root not in the DAG')
    D = P4aDag(dag)
    # post-order of the root's sub-DAG (children in DAG order), then parents before children
    order, seen, st = [], set(), [(root, 0)]
    while st:
        v, done = st.pop()
        if done:
            order.append(v)
            continue
        if v in seen:
            continue
        seen.add(v)
        st.append((v, 1))
        for c in reversed(dag[v][1]):
            st.append((c, 0))
    inf = None
    iota, live, pruned = {root: Fraction(1)}, {root}, set()
    for v in reversed(order):
        if v not in live:
            continue
        op, ch, prm = dag[v]
        if v != root and tau > 0 and op != 'L' and D.sup(v) and not D.empty(v) and iota[v] is not inf and iota[v] <= tau:
            pruned.add(v)
            continue
        if D.sup(v) and D.empty(v):
            continue
        if op in 'MCVW':
            pos, neg = p4a_branches(op, prm)
            g = abs(Fraction(pos[0]) - Fraction(neg[0]))
        elif op == 'X':
            g = Fraction(1)
        else:
            g = inf
        for c in ch:
            live.add(c)
            if g is inf or iota.get(v) is inf or iota.get(c, 0) is inf:
                iota[c] = inf
            else:
                iota[c] = iota.get(c, Fraction(0)) + iota[v] * g
    byid = {n['id']: n for n in a['nodes']}
    if set(byid) != live:
        raise Reject('PRUNE_RULE', where, 'certified nodes %s != the live sub-DAG under tau %s (missing %s, extra %s)' % (
            len(byid), len(live), sorted(live - set(byid))[:5], sorted(set(byid) - live)[:5]))
    val, kind, wxs = {}, {}, {}
    for v in order:
        if v not in live:
            continue
        op, ch, prm = dag[v]
        n = byid[v]
        if v in pruned:
            kind[v], val[v] = 'P', (0.0, 1.0, 0.0, 1.0)
        elif op in 'MCVW' and kind.get(ch[0]) in ('P', 'B'):
            br = p4a_branches(op, prm)
            if br is None:
                kind[v], val[v] = 'E', None
            else:
                x = val[ch[0]]
                s = ivb_strength(br[0][0], br[1][0], (x[0], x[1]))
                c = ivb_mp_conf((x[0], x[1]), (x[2], x[3]), br[0], br[1])
                kind[v], val[v] = 'B', (s[0], s[1], max(c[0], 0.0), min(c[1], 1.0))
        elif op == 'X' and any(kind.get(c) in ('P', 'B') for c in ch):
            cands = [val[c] for c in ch if kind[c] != 'E']
            m = max(b[2] for b in cands)
            win = [b for b in cands if b[3] >= m]
            sl, sh, chi = min(b[0] for b in win), max(b[1] for b in win), max(b[3] for b in win)
            mws = max([0.0] + [minus_lo(b[1], b[0]) for b in win])
            kind[v], val[v] = 'B', (sl, sh, m, chi)
            wxs[v] = max(0.0, minus_hi(minus_hi(sh, sl), mws))
        else:
            if any(kind.get(c) in ('P', 'B') for c in ch):
                raise Reject('PRUNE_RULE', '%s node %s' % (where, v), 'op %s over a pruned sub-DAG (not prunable)' % op)
            req = required_side(n['op'])
            side = n.get('side', {})
            for name in req:
                if name not in side:
                    raise Reject('SIDE_CONDITION_MISSING', '%s node %s' % (where, v), '%s (op %s)' % (name, op))
            # a child outside the live sub-DAG hangs under a structurally empty node (an inconsistent inversion, an
            # empty premise): its value is never used; its emptiness (children.nonempty) is the structural one
            kids = {c: ((None if kind[c] == 'E' else (val[c][0], val[c][2])) if c in kind else (None if D.empty(c) else (0.5, 0.5))) for c in ch}
            tv, got = evaluate(n, kids, 'propagate')
            for name in req:
                if name in got and got[name] != side[name]:
                    raise Reject('SIDE_CONDITION_FALSE', '%s node %s' % (where, v), '%s certified %r, recomputed %r' % (name, side[name], got[name]))
            kind[v], val[v] = ('E', None) if tv is None else ('X', (tv[0], tv[0], tv[1], tv[1]))
        # the certified record of this node against the recomputation
        ck = n.get('p4a_kind')
        if ck != kind[v]:
            raise Reject('PRUNE_RULE' if 'P' in (ck, kind[v]) else 'IV_NOT_CONTAINED', '%s node %s' % (where, v), 'certified kind %r, recomputed %r' % (ck, kind[v]))
        if bool(n['empty']) != (kind[v] == 'E'):
            raise Reject('SIDE_CONDITION_FALSE', '%s node %s' % (where, v), 'certified empty=%s, recomputed %s' % (n['empty'], kind[v] == 'E'))
        if iota[v] is not inf and Fraction(fx(n.get('iota', '-0x1p+0'))) < iota[v]:
            raise Reject('MASS_UNDERSTATED', '%s node %s' % (where, v), 'certified influence %s < recomputed %s' % (n.get('iota'), float(iota[v])))
        if kind[v] == 'X' and not tv_same((val[v][0], val[v][2]), (fx(n['tv'][0]), fx(n['tv'][1]))):
            raise Reject('TV_MISMATCH', '%s node %s' % (where, v), 'recomputed %s, certified %s' % (show((val[v][0], val[v][2])), n['tv']))
        if kind[v] == 'B':
            b = [fx(x) for x in n['box']]
            r = val[v]
            if not (b[0] <= r[0] and r[1] <= b[1] and b[2] <= r[2] and r[3] <= b[3]):
                raise Reject('IV_NOT_CONTAINED', '%s node %s' % (where, v), 'certified box %s does not contain the recomputed %s' % (
                    [x.hex() for x in b], [x.hex() for x in r]))
    # the answer: emptiness, interval, mass, composed bound, budgets, references
    rk = kind[root]
    if (rk == 'E') != bool(a['empty']) or info['kind'] != {'E': 'E', 'X': 'X', 'B': 'I'}[rk]:
        raise Reject('ANSWER_LIST_MISMATCH', where, 'answer kind %s, recomputed root %s' % (info['kind'], rk))
    mass = sum((iota[u] for u in pruned), Fraction(0))
    if Fraction(fx(info['mass'])) < mass:
        raise Reject('MASS_UNDERSTATED', where, 'certified pruned mass %s < recomputed %s' % (info['mass'], float(mass)))
    if fx(info['mass']) > eps_s or mass > Fraction(eps_s):
        raise Reject('MASS_OVER_BUDGET', where, 'pruned mass %s over the budget %s' % (info['mass'], eps_s))
    if info['nprune'] != len(pruned):
        raise Reject('PRUNE_RULE', where, 'certified %s pruned nodes, recomputed %s' % (info['nprune'], len(pruned)))
    if fx(info['C']) != 0.0 or any(dag[v][0] not in P4A_OPS for v in live if v in byid and kind[v] == 'B'):
        raise Reject('COMPOSED_BOUND', where, 'the second-order constant is 0 for ops %s with constant branches; certified C %s' % (P4A_OPS, info['C']))
    es = mass
    for v in live:
        if kind[v] == 'B':
            es += iota[v] * Fraction(wxs[v]) if dag[v][0] == 'X' else iota[v] * P4A_RHO
    if Fraction(fx(info['E_s'])) < es:
        raise Reject('COMPOSED_BOUND', where, 'certified E_s %s < recomputed %s' % (info['E_s'], float(es)))
    if fx(info['E_s']) > eps_s:
        raise Reject('EPS_EXCEEDED', where, 'E_s %s over eps_s %s' % (info['E_s'], eps_s))
    iv = [fx(x) for x in a['iv']] if a['iv'] else None
    if rk != 'E':
        r = val[root]
        if Fraction(r[1]) - Fraction(r[0]) > Fraction(fx(info['E_s'])):
            raise Reject('COMPOSITION_FALSE', where, 'recomputed strength width %s > E_s %s' % (r[1] - r[0], info['E_s']))
        if iv is None or len(iv) != 4 or not (iv[0] <= r[0] and r[1] <= iv[1] and iv[2] <= r[2] and r[3] <= iv[3]):
            raise Reject('IV_NOT_CONTAINED', where, 'certified interval %s does not contain the recomputed %s' % (a['iv'], [x.hex() for x in r]))
        if Fraction(iv[1]) - Fraction(iv[0]) > Fraction(eps_s) or Fraction(iv[3]) - Fraction(iv[2]) > Fraction(eps_c):
            raise Reject('EPS_EXCEEDED', where, 'certified interval wider than eps (%s, %s)' % (eps_s, eps_c))
        if rk == 'X' and not tv_same((r[0], r[2]), (fx(a['tv'][0]), fx(a['tv'][1]))):
            raise Reject('TV_MISMATCH', where, 'exact answer recomputed %s, certified %s' % (show((r[0], r[2])), a['tv']))
    for src in ('served', 'oracle'):
        ref = a.get(src)
        if ref is None:
            if src in ctx.get('refs', ()):
                raise Reject('REFERENCE_MISSING', where, 'no %s reference: the comparison is required, not optional' % src)
            continue
        if ref.get('empty'):
            if rk != 'E':
                raise Reject('ORACLE_OUTSIDE' if src == 'oracle' else 'TV_MISMATCH', where, '%s says no proof, the answer has one' % src)
            continue
        if rk == 'E':
            raise Reject('ORACLE_OUTSIDE' if src == 'oracle' else 'TV_MISMATCH', where, '%s has a value, the answer is no proof' % src)
        if src == 'served':
            if [fx(x) for x in ref['iv']] != iv:
                raise Reject('TV_MISMATCH', where, 'served interval %s != certified %s' % (ref['iv'], a['iv']))
        else:
            s, c = fx(ref['tv'][0]), fx(ref['tv'][1])
            if not (iv[0] <= s <= iv[1] and iv[2] <= c <= iv[3]):
                raise Reject('ORACLE_OUTSIDE', where, 'the full-closure value %s is outside the certified interval %s' % (ref['tv'], a['iv']))
    return len(byid)


# ---------------------------------------------------------------- coverage (P3B): which queries the pack serves natively
# TOKEN: a comment, a string, a parenthesis or an atom. CALL_START: a comment, a string, or the parenthesis that opens a
# native call; comments and strings are matched whole, so that a call written inside one is never taken for a call
TOKEN, CALL_START = (re.compile(r';[^\n]*|"(?:[^"\\]|\\.)*"|\(|\)|[^\s()";]+'),
                     re.compile(r';[^\n]*|"(?:[^"\\]|\\.)*"|\((?=(?:pln-qi|pln-qi-eff)[\s()])'))


def sexp_at(text, pos):
    """the s-expression that starts at text[pos] == '(' (a list of atoms and lists; strings kept as atoms)"""
    stack = [[]]
    for m in TOKEN.finditer(text, pos):
        t = m.group(0)
        if t[0] == ';':
            continue
        if t == '(':
            stack.append([])
        elif t == ')':
            if len(stack) < 2:
                raise Reject('COVERAGE_MISSING', 'replay', 'unbalanced ) in the replay file at %d' % m.start())
            done = stack.pop()
            stack[-1].append(done)
            if len(stack) == 1:
                return done
        else:
            stack[-1].append(t)
    raise Reject('COVERAGE_MISSING', 'replay', 'unbalanced ( in the replay file at %d' % pos)


def sexp_read(text):
    """the first form of a text (a kb.map statement), as a one-element list"""
    for m in TOKEN.finditer(text):
        t = m.group(0)
        if t[0] == ';':
            continue
        if t == ')':
            raise Reject('COVERAGE_MISSING', 'map', 'unbalanced ) in a statement')
        return [sexp_at(text, m.start()) if t == '(' else t]
    return ['']


def sexp_show(form):
    """canonical text of a parsed form: atoms as read, one space between the elements of a list"""
    if isinstance(form, str):
        return form
    parts = []
    for element in form:
        parts.append(sexp_show(element))
    return '(%s)' % ' '.join(parts)


# argument positions of NK and STMT in the two native call forms of the router's replay programs
NATIVE_CALLS = {'pln-qi': (7, 3, 5), 'pln-qi-eff': (11, 7, 9)}


def native_calls(text):
    """every (pln-qi ..) / (pln-qi-eff ..) call in the replay text with a concrete NK (the definitions of these functions
    have the variable $nk there), outside comments and strings; a call nested in another form counts too"""
    out = []
    for m in CALL_START.finditer(text):
        if m.group(0) != '(':
            continue
        x = sexp_at(text, m.start())
        size, at_nk, at_stmt = NATIVE_CALLS[x[0]]
        if len(x) != size:
            raise Reject('COVERAGE_MISSING', 'replay', '%s call with %d fields: %s' % (x[0], len(x), sexp_show(x)[:120]))
        nk, stmt = x[at_nk], x[at_stmt]
        if isinstance(nk, str) and nk.startswith('$'):
            continue
        out.append((x[0], nk, sexp_show(stmt)))
    return out


def coverage(cert, ctx):
    """every root of every natively served query has a certified record (the records themselves are checked above)"""
    mode = ctx.get('coverage') or ('replay' if ctx.get('replay') else None)
    if mode not in ('replay', 'all'):
        raise Reject('CONTEXT_MISSING', 'coverage', 'the full context needs --replay (or --coverage all): which queries are native')
    dag, dq = parse_dag(ctx['dag'])
    _labels, mq = parse_map(ctx['map'])
    if mode == 'all':
        required = sorted(dq)
    else:
        if not ctx.get('replay') or not os.path.exists(ctx['replay']):
            raise Reject('CONTEXT_MISSING', 'replay', '--coverage replay needs the replay file')
        if pack_residual(cert) != file_sha(ctx['replay']):
            raise Reject('RESIDUAL_MISMATCH', 'replay', 'coverage is read from a replay file the certificate does not bind')
        with open(ctx['replay'], errors='replace') as f:
            calls = native_calls(f.read())
        by_nk = {}
        for qi, (nk, stmt) in mq.items():
            by_nk.setdefault(nk, []).append((qi, stmt))
        required = []
        for head, nk, stmt in calls:
            hits = by_nk.get(nk, [])
            if not hits:
                raise Reject('COVERAGE_MISSING', 'replay %s' % nk, 'served natively (%s) but the pack has no such query' % head)
            match = [qi for qi, st in hits if sexp_show(sexp_read(st)[0]) == stmt]
            if len(match) != 1:
                raise Reject('COVERAGE_MISSING', 'replay %s' % nk, 'statement %s does not bind one pack query' % stmt[:80])
            required.append(match[0])
    have = {(a['qi'], a['root']) for a in cert['answers']}
    for qi in sorted(set(required)):
        if qi not in dq:
            raise Reject('COVERAGE_MISSING', 'q%s' % qi, 'a native query with no DAG query line')
        for root in dq[qi]:
            if (qi, root) not in have:
                raise Reject('COVERAGE_MISSING', 'q%s root %s' % (qi, root),
                             'the pack serves this query natively (%s) and the certificate has no record for it' % mode)
    ctx['covered'] = len(set(required))


def pack_residual(cert):
    return (cert.get('pack', {}).get('residual') or {}).get('replay')


def fold_order_rule(n, byid, where):
    """the order rule of a certified fold, from the certified data alone.
    p9-fitted (P9 folds, registry 'fold op:F'): members are facts (leaves) first, in KB order, then derived modus-ponens
       proofs by strength high to low; derived proofs of equal strength must carry one TV (else the order would matter
       for the proof text), tied by fact index.
    kb-order (base rates folded at export): facts only, in KB order.
    dag-order (A, B, O, R, X): the exporter's order; bound by the DAG check (a permutation is FOLD_ORDER there)."""
    fd = n['fold']
    rule = fd.get('order')
    if rule == 'dag-order':
        return
    if rule not in ('p9-fitted', 'kb-order'):
        raise Reject('FOLD_ORDER', where, 'unknown order rule %r' % rule)
    mem = fd.get('members')
    if not isinstance(mem, list) or len(mem) != len(n['ch']):
        raise Reject('FOLD_ORDER', where, 'fold members do not list the children')
    kinds = []
    for c, m in zip(n['ch'], mem):
        if m.get('node') != c:
            raise Reject('FOLD_ORDER', where, 'member %s is not child %s at its position' % (m.get('node'), c))
        cn = byid.get(c)
        if cn is None:
            raise Reject('SCHEMA_INVALID', where, 'member %s not certified' % c)
        isfact = cn['op'] == 'L'
        isder = cn['op'] == 'M' and len(cn['ch']) == 1 and byid.get(cn['ch'][0], {}).get('op') == 'L'
        k = m.get('kind')
        if not ((k == 'fact' and isfact) or (k == 'derived' and isder)):
            raise Reject('FOLD_ORDER', where, 'member %s kind %r does not match its op' % (c, k))
        kinds.append(k)
    if rule == 'kb-order' and any(k != 'fact' for k in kinds):
        raise Reject('FOLD_ORDER', where, 'kb-order fold with a derived member')
    if 'derived' in kinds and 'fact' in kinds[kinds.index('derived'):]:
        raise Reject('FOLD_ORDER', where, 'a fact after a derived member (rule: facts first)')
    facts = [m for m in mem if m['kind'] == 'fact']
    for x, y in zip(facts, facts[1:]):
        if x.get('kb_index') is not None and y.get('kb_index') is not None and not x['kb_index'] < y['kb_index']:
            raise Reject('FOLD_ORDER', where, 'facts not in KB order (%s, %s)' % (x['kb_index'], y['kb_index']))
    der = [(m, byid[m['node']]) for m in mem if m['kind'] == 'derived']
    for (mx, x), (my, y) in zip(der, der[1:]):
        sx, sy = fx(x['tv'][0]), fx(y['tv'][0])
        if sx < sy:
            raise Reject('FOLD_ORDER', where, 'derived members not by strength high to low (%r before %r)' % (sx, sy))
        if sx == sy:
            if x['tv'] != y['tv']:
                raise Reject('FOLD_ORDER', where, 'a strength tie with two TVs: the order is not determined')
            if mx.get('kb_index') is not None and my.get('kb_index') is not None and mx['kb_index'] > my['kb_index']:
                raise Reject('FOLD_ORDER', where, 'tie not ordered by fact index')


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    line, rc = run(argv)
    print(line)
    return rc


def run(argv):
    """one check, as the command line gives it: (the verdict line, the exit code). The long-lived checker
    (p3b_checkd.py) calls exactly this per request; nothing is kept between calls but the imported code."""
    PHASES.clear()
    path = argv[1]
    ctx = {}
    keys = {'--dag': 'dag', '--map': 'map', '--registry': 'registry', '--override': 'override', '--tvlib': 'tvlib',
            '--decl': 'decl', '--manifest': 'manifest', '--replay': 'replay', '--served-out': 'served_out', '--use': 'use',
            '--coverage': 'coverage', '--refs': 'refs', '--empty-proofs': 'empty_proofs'}
    as_json = False
    i = 2
    while i < len(argv):
        k = argv[i]
        if k == '--json':
            as_json = True
            i += 1
            continue
        if k == '--standalone':
            ctx['standalone'] = True
            i += 1
            continue
        if i + 1 >= len(argv) or (k not in keys and k != '--entry'):
            return 'P3A_REPLAY REJECT reason=SCHEMA_INVALID where=argv detail=bad_option_%s' % k, 2
        if k == '--entry':
            for key, fn in (('dag', 'kb.dag'), ('map', 'kb.map'), ('decl', 'decl.json'), ('manifest', 'manifest.json')):
                ctx[key] = os.path.join(argv[i + 1], fn)
        else:
            ctx[keys[k]] = argv[i + 1]
        i += 2
    t0 = time.perf_counter()
    try:
        with open(path) as f:
            cert = json.load(f)
        t1 = time.perf_counter()
        nn = check(cert, ctx)
        ms = (time.perf_counter() - t0) * 1000.0
        if os.environ.get('P3A_PROFILE'):   # phase times (ms) to stderr: load = read + parse the JSON, check = the rest
            sys.stderr.write('P3A_PROFILE replay load_ms=%.2f %s\n' % ((t1 - t0) * 1000.0, ' '.join('%s_ms=%.2f' % kv for kv in PHASES.items())))
        v = 'ACCEPT_STANDALONE' if ctx.get('standalone') else 'ACCEPT'   # standalone is never an acceptance (exit 3)
        out = {'verdict': v, 'answers': len(cert['answers']), 'nodes': nn, 'ms': round(ms, 2), 'covered': ctx.get('covered', -1)}
        line = 'P3A_REPLAY %s answers=%d nodes=%d covered=%d ms=%.1f' % (v, out['answers'], nn, out['covered'], ms)
        rc = 3 if ctx.get('standalone') else 0
    except Reject as e:
        ms = (time.perf_counter() - t0) * 1000.0
        out = {'verdict': 'REJECT', 'reason': e.reason, 'where': e.where, 'detail': e.detail, 'ms': round(ms, 2)}
        line = 'P3A_REPLAY REJECT reason=%s where=%s detail=%s ms=%.1f' % (e.reason, e.where.replace(' ', '_'), e.detail.replace(' ', '_'), ms)
        rc = 1
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as e:
        ms = (time.perf_counter() - t0) * 1000.0
        out = {'verdict': 'REJECT', 'reason': 'SCHEMA_INVALID', 'where': 'parse', 'detail': repr(e), 'ms': round(ms, 2)}
        line = 'P3A_REPLAY REJECT reason=SCHEMA_INVALID where=parse detail=%s ms=%.1f' % (repr(e).replace(' ', '_')[:200], ms)
        rc = 1
    return (json.dumps(out, sort_keys=True) if as_json else line), rc


if __name__ == '__main__':
    sys.exit(main(sys.argv))
