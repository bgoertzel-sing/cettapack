#!/usr/bin/env python3
"""sc-p1 v3: build PREFIX.replay.metta from PREFIX.replay.tmpl and the stdout of a capture run.
The capture run (PREFIX.capture.metta) prints each static compileadd's results as one line (cap J (r1 r2 ...)).
Replay definition J returns the same results: (= (pln-replay J) (superpose (r1 r2 ...))).
usage: mk_replay.py PREFIX CAPTURE_STDOUT [EXPANDED_OUT]   -> PREFIX.replay.metta, prints 'replay N defs'
EXPANDED_OUT: the capture stdout with every tagged line replaced by its elements, one per line (what the
plain program prints); run_gate.sh compares it with the real plain stdout."""
import sys, os
pref, capout = sys.argv[1:3]
def elems(lst):
    assert lst[0] == '(' and lst[-1] == ')', lst[:40]
    out = []; d = 0; st = None; i = 1; n = len(lst) - 1
    while i < n:
        c = lst[i]
        if c == '"':
            if d == 0 and st is None: st = i
            i += 1
            while lst[i] != '"': i += 2 if lst[i] == '\\' else 1
        elif c == '(':
            if d == 0 and st is None: st = i
            d += 1
        elif c == ')':
            d -= 1
            if d == 0: out.append(lst[st:i + 1]); st = None
        elif c == ' ':
            if d == 0 and st is not None: out.append(lst[st:i]); st = None
        elif d == 0 and st is None: st = i
        i += 1
    if st is not None: out.append(lst[st:n])
    return out
import re
def canon(e):
    # the printer numbers variables per printed atom, in order of first appearance; inside the collapsed list
    # the numbering runs on across elements, so renumber each element from $V0
    m = {}
    return re.sub(r'\$V\d+', lambda v: m.setdefault(v.group(0), '$V%d' % len(m)), e)
exp = []
defs = {}
# p2c (t-2026-12-06-cettapack-sc-p2c-live) open-query gate: (capq QX KERNEL-LIST CHAINER-ANSWERS) lines from the capture
# (gen_lazy.py pln_capq.metta) are not program output; each decides whether open query QX is served natively.
CAPQ = {}; CAPQC = {}
P2C = os.environ.get('CETTAPACK_P2C', '1') != '0'
# p2d (t-2026-12-06-cettapack-sc-p2d-cold-side-effects): writer detection. The capture prints (capw RQ KIND NAME PRE POST)
# for each item of the chainer's cross-query state (bench/sc1/lazy/p2d_state.py) that routed query RQ changed, then
# (capw-end RQ). Not program output. CETTAPACK_P2D=0 restores main 1a50f24's behaviour.
P2D = P2C and os.environ.get('CETTAPACK_P2D', '1') != '0'
CAPW = {}; CAPWEND = {}
# p2h (t-2026-12-07-cettapack-sc-p2h-contracts): the pack's declaration (decl.json of its cache entry; the router passes
# P2H_DECL with the checks on; unset: nothing below changes). The declared contract says how a native answer list may be
# compared with the chainer's before the query is served natively: ordered-stream (default) as a sequence (as before);
# bag as a multiset (multiplicity-preserving: legal in counting and Bool); set after a dedup pass, which
# contracts/p2h_decl.py refuses unless the weight domain is Bool (MERGE_REFUSED, the query stays on the chainer);
# observation:final-stv statements and TVs in order, proof terms not compared.
P2H = None
if os.environ.get('P2H_DECL'):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'contracts')); import p2h_decl
    P2H = p2h_decl.load_decl()
def p2h_relax(ks, cs, sts=None, tvs=None):
    # (decision, why) for answer lists that are not equal as sequences, or None (the default rule decides)
    if not P2H: return None
    c, w = P2H.get('contract'), P2H.get('weight')
    if c == 'bag':
        if p2h_decl.bag_equal(ks, cs): return 'SERVE', 'p2h contract bag: same multiset (multiplicities kept)'
        return 'FALLBACK', 'p2h contract bag: multisets differ (kernel %d, chainer %d)' % (len(ks), len(cs))
    if c == 'set':
        try:
            if p2h_decl.set_equal(w, ks, cs): return 'SERVE', 'p2h contract set: same support (dedup legal: weight %s)' % w
            return 'FALLBACK', 'p2h contract set: supports differ'
        except p2h_decl.MergeRefused as e: return 'FALLBACK', 'MERGE_REFUSED %s' % e
    if c == 'observation:final-stv' and sts is not None and len(ks) == len(cs) and sts[0] == sts[1] and tvs[0] == tvs[1]:
        return 'SERVE', 'p2h observation final-stv: statements and TVs equal (proof terms not observed)'
    return None
for l in open(capout):
    l = l.rstrip('\n')
    if P2D and l.startswith('(capw '): e = elems(l); CAPW.setdefault(int(e[1]), []).append(tuple(e[2:6])); continue
    if P2D and l.startswith('(capw-end '): k_ = int(l[len('(capw-end '):-1]); CAPWEND[k_] = CAPWEND.get(k_, 0) + 1; continue
    if P2C and l.startswith('(capq '): CAPQ.setdefault(int(l.split(' ', 2)[1]), []).append(l); continue
    if P2C and l.startswith('(capqc '): CAPQC.setdefault(int(l.split(' ', 2)[1]), []).append(l); continue
    if not l.startswith('(cap '): exp.append(l); continue
    rest = l[len('(cap '):-1]
    j, lst = rest.split(' ', 1)
    defs[int(j)] = lst; exp.extend(canon(e) for e in elems(lst))
t = open(pref + '.replay.tmpl').read()
MODEL = {}
if P2D and os.path.exists(pref + '.p2dmodel.json'):
    import json
    MODEL = json.load(open(pref + '.p2dmodel.json'))
IDC = set(MODEL.get('id_counters', []))
WLOG = []; EFF_USED = [0]
EFF_MAX = int(os.environ.get('P2D_EFFECT_MAX', '262144'))
def evars(txt, tag):
    return re.sub(r'\$V(\d+)', lambda m: '$pln_e%s_%s' % (tag, m.group(1)), txt)
def writer(q, kind):
    # p2d: (is_writer, why, effect). A routed query is a writer if, on the capture run, it changed a cross-query space (its
    # variant_sha1 digest changed, so a re-store in another order also counts as a change) or a counter
    # that is not an id counter, and something runs after it. Id counters only name fresh objects; whether a skipped
    # increment shows in the output is left to the whole-file gate. effect: when the query ran exactly once on the capture
    # and changed only spaces, the spaces' contents after it, so that a native answer can replay the effect
    # (pln-qi-eff: ingest the deferred compileadds before it, answer natively, then set each space to its recorded
    # content); None otherwise (the writer stays on the chainer).
    rq = q['rq']; eff = None
    if rq not in CAPWEND: r = (True, 'write check not evaluated on capture')
    else:
        ch = []; chs = []; ids = []; ro = []
        for k, n, a, b in CAPW.get(rq, []):
            if k == 'space' and a == '-':
                ch.append(n); chs.append((n, b))   # digest changed; b = content after the query
            elif k == 'space':
                ea = sorted(canon(x) for x in (elems(a) if a.startswith('(') else [a]))
                eb = sorted(canon(x) for x in (elems(b) if b.startswith('(') else [b]))
                if ea == eb: ro.append(n)
                else: ch.append(n); chs.append((n, b))
            elif n in IDC: ids.append(n)
            else: ch.append(n)
        extra = (' (id counters advanced: %s)' % ','.join(ids) if ids else '') + (' (re-stored in another order: %s)' % ','.join(ro) if ro else '')
        if ch and q.get('later', True):
            r = (True, 'writes cross-query state read later: %s%s' % (','.join(ch), extra))
            if len(chs) == len(ch) and CAPWEND.get(rq) == 1 and len(set(n for n, b in chs)) == len(chs) and sum(len(b) for n, b in chs) <= EFF_MAX:
                eff = '(%s)' % ' '.join('(%s %s)' % (n, evars(b, '%d_%d' % (rq, i))) for i, (n, b) in enumerate(chs))
            elif CAPWEND.get(rq) != 1: r = (True, r[1] + ' (ran %d times on the capture)' % CAPWEND.get(rq))
        elif ch: r = (False, 'writes %s but nothing runs after it%s' % (','.join(ch), extra))
        else: r = (False, 'no cross-query write%s' % extra)
    WLOG.append('WRITEQ %s rq=%d %s %s writer=%s %s%s' % (kind, rq, q['nk'], q['stmt'], 'yes' if r[0] else 'no', r[1], ' effect=replayable' if eff else ''))
    return r[0], r[1], eff
def eff_q(q, eff):
    qi = q['qi']; assert qi.startswith('(pln-qi '), qi[:40]
    EFF_USED[0] += 1
    ng = q.get('ng', 0)
    return '(pln-qi-eff %d %d %d %s %s' % (q['rq'], ng, ng - 1, eff, qi[len('(pln-qi '):])
def unq(s):
    assert s[0] == '"' and s[-1] == '"', s[:40]
    o = []; i = 1
    while i < len(s) - 1:
        if s[i] == '\\': o.append(s[i + 1]); i += 2
        else: o.append(s[i]); i += 1
    return ''.join(o)
def openq_decide(q, lines):
    # serve iff every capture line for this query has a non-empty kernel list whose bound atoms equal the chainer's
    # answer statements as a sequence (same atoms, same multiplicity, same order) and at most 64 answers
    if not lines: return 'FALLBACK', 'query not evaluated on capture', 0, 0
    v = None
    for l in lines:
        e = elems(l)
        if len(e) != 4: return 'FALLBACK', 'malformed capq line', 0, 0
        kl = elems(e[2]); kl = elems(kl[0]) if kl and kl[0].startswith('(') else []
        ks = []
        for a in kl:
            ae = elems(a)
            if len(ae) != 3 or ae[0] != 'ans' or not ae[1].startswith('"'): return 'FALLBACK', 'malformed kernel entry', 0, 0
            ks.append(unq(ae[1]))
        cs = []
        for a in (elems(e[3]) if e[3].startswith('(') else []):
            ae = elems(a) if a.startswith('(') else []
            if len(ae) != 4 or ae[0] != ':': return 'FALLBACK', 'chainer answer not (: prf stmt tv)', len(ks), 0
            cs.append(ae[2])
        if v is not None and v != (ks, cs): return 'FALLBACK', 'capture lines differ', len(ks), len(cs)
        v = (ks, cs)
    ks, cs = v
    if not ks: return 'FALLBACK', 'no kernel answer', 0, len(cs)
    if len(ks) > 64: return 'FALLBACK', 'more than 64 kernel answers', len(ks), len(cs)
    if ks == cs: return 'SERVE', 'bound atoms equal in order', len(ks), len(cs)
    r_ = p2h_relax(ks, cs)
    if r_: return r_[0], r_[1], len(ks), len(cs)
    if sorted(ks) == sorted(cs): return 'FALLBACK', 'same bound atoms, different order', len(ks), len(cs)
    return 'FALLBACK', 'bound atoms differ (kernel %d, chainer %d, common %d)' % (len(ks), len(cs), len(set(ks) & set(cs))), len(ks), len(cs)
if P2C and os.path.exists(pref + '.openq.json'):
    import json
    OQ = json.load(open(pref + '.openq.json')); log = []
    for q in OQ:
        d, why, nk_, nc_ = openq_decide(q, CAPQ.get(q['qx'], []))
        ef_ = None
        if P2D:
            w_, ww_, ef_ = writer(q, 'open')
            if w_ and d == 'SERVE' and ef_: why = why + '; writer, effect replayed: ' + ww_
            elif w_ and d == 'SERVE': d, why = 'FALLBACK', 'kept on the chainer: ' + ww_
            if not w_: ef_ = None
        log.append('OPENQ %d rq=%d %s %s %s kernel=%d chainer=%d %s' % (q['qx'], q['rq'], q['nk'], q['stmt'], d, nk_, nc_, why))
        assert t.count('(pln-qx %d)' % q['qx']) == 1, q['qx']
        t = t.replace('(pln-qx %d)' % q['qx'], (eff_q(q, ef_) if ef_ else q['qi']) if d == 'SERVE' else q['qo'], 1)
    open(pref + '.openq.log', 'w').write(''.join(x + '\n' for x in log))
    assert '(pln-qx ' not in t
def closedq_decide(q, lines):
    # serve iff every capture line for this query prints a non-empty native answer list identical (same printed atoms,
    # same order, same multiplicity) to the chainer's answer list
    if not lines: return 'FALLBACK', 'query not evaluated on capture'
    v = None
    for l in lines:
        e = elems(l)
        if len(e) != 6: return 'FALLBACK', 'malformed capqc line'
        if v is not None and v != tuple(e[2:6]): return 'FALLBACK', 'capture lines differ'
        v = tuple(e[2:6])
    N, K, nat, ch = v
    if N == '0': return 'FALLBACK', 'kernel has no answer'
    if K != N: return 'FALLBACK', 'kernel answer without a proof fact (proof form not rendered; guard prefix %s of %s)' % (K, N)
    if nat == '()': return 'FALLBACK', 'native join or pattern unify gave no answer'
    if nat == ch: return 'SERVE', 'native answers equal the chainer answers'
    # the printer numbers variables across the whole capqc line; the program prints each answer atom on its own, numbered
    # from $V0, so compare answers element by element with per-element numbering (canon), as the expanded capture does
    ne = [canon(a) for a in elems(nat)]; ce = [canon(a) for a in elems(ch)] if ch.startswith('(') else []
    if ne == ce: return 'SERVE', 'native answers equal the chainer answers (variables renumbered per answer)'
    if P2H:
        st_ = lambda a: elems(a)[2] if a.startswith('(') and len(elems(a)) == 4 else a
        tv_ = lambda a: elems(a)[3] if a.startswith('(') and len(elems(a)) == 4 else a
        r_ = p2h_relax(ne, ce, ([st_(a) for a in ne], [st_(a) for a in ce]), ([tv_(a) for a in ne], [tv_(a) for a in ce]))
        if r_: return r_
    if sorted(ne) == sorted(ce): return 'FALLBACK', 'same answers, different order'
    nst = [elems(a)[2] if a.startswith('(') and len(elems(a)) == 4 else a for a in ne]
    cst = [elems(a)[2] if a.startswith('(') and len(elems(a)) == 4 else a for a in ce]
    ntv = [elems(a)[3] if a.startswith('(') and len(elems(a)) == 4 else a for a in ne]
    ctv = [elems(a)[3] if a.startswith('(') and len(elems(a)) == 4 else a for a in ce]
    if len(ne) != len(ce): return 'FALLBACK', 'answer count differs (native %d, chainer %d)' % (len(ne), len(ce))
    if nst == cst and ntv == ctv: return 'FALLBACK', 'proof differs (statement and TV equal)'
    if nst == cst: return 'FALLBACK', 'TV differs'
    return 'FALLBACK', 'answers differ'
if P2C and os.path.exists(pref + '.closedq.json'):
    import json
    CQ = json.load(open(pref + '.closedq.json')); log = []
    for q in CQ:
        d, why = closedq_decide(q, CAPQC.get(q['qx'], []))
        ef_ = None
        if P2D:
            w_, ww_, ef_ = writer(q, 'closed')
            if w_ and d == 'SERVE' and ef_: why = why + '; writer, effect replayed: ' + ww_
            elif w_ and d == 'SERVE': d, why = 'FALLBACK', 'kept on the chainer: ' + ww_
            if not w_: ef_ = None
        log.append('CLOSEDQ %d rq=%d %s %s %s %s' % (q['qx'], q['rq'], q['nk'], q['stmt'], d, why))
        assert t.count('(pln-qc %d)' % q['qx']) == 1, q['qx']
        t = t.replace('(pln-qc %d)' % q['qx'], (eff_q(q, ef_) if ef_ else q['qi']) if d == 'SERVE' else q['fb'], 1)
    open(pref + '.closedq.log', 'w').write(''.join(x + '\n' for x in log))
    assert '(pln-qc ' not in t
if P2D and os.path.exists(pref + '.writeq.json'):
    import json
    for q in json.load(open(pref + '.writeq.json')):
        w_, ww_, ef_ = writer(q, 'defq')
        assert t.count('(pln-qw %d)' % q['wx']) == 1, q['wx']
        t = t.replace('(pln-qw %d)' % q['wx'], (eff_q(q, ef_) if ef_ else q['fb']) if w_ else q['qi'], 1)
    assert '(pln-qw ' not in t
if P2D: open(pref + '.writeq.log', 'w').write(''.join(x + '\n' for x in WLOG))
need = t.count('!(pln-replay ')
assert sorted(defs) == list(range(need)), ('capture lines', len(defs), 'directives', need)
# replay data are plain atoms (pln-rep J (r1 r2 ...)), not one function definition per directive:
# 3957 definitions made the w3 replay file take 15.5 s to load, against 0.12 s without replay
mode = os.environ.get('REPLAY_MODE', 'atoms')
if mode == 'defs':
    body = '\n'.join('(= (pln-replay %d) (superpose %s))' % (j, defs[j]) for j in range(need))
else:
    body = '\n'.join(['(= (pln-replay $j) (let $l (collapse (match &self (pln-rep $j $x) $x)) (let $m (car-atom $l) (superpose $m))))']
                      + ['(pln-rep %d %s)' % (j, defs[j]) for j in range(need)])
if EFF_USED[0]:
    # p2d effect replay: pln-qi-eff (definitions only in replay files that use them)
    body = '\n'.join([body,
        '(= (pln-wadd $sp $A) (if (== $A ()) done (let $a (car-atom $A) (let $_ (add-atom $sp $a) (pln-wadd $sp (cdr-atom $A))))))',
        '(= (pln-wset $L) (if (== $L ()) done (let ($sp $atoms) (car-atom $L) (let $_ (remove-all-atoms $sp) (let $_2 (pln-wadd $sp $atoms) (pln-wset (cdr-atom $L)))))))',
        # the effect of writer RQ is applied where the plain program had it: after the deferred groups before the query
        # (G of them) and before group G. pln-qi-eff answers natively and registers the effect; it is applied at once if
        # groups 0..G-1 are already ingested, else by pln-ingest-upto just before it ingests group G (or at its end).
        # Effects are applied in program order. A program that never ingests group G again never observes it.
        '(= (pln-qi-eff $rq $g $last $effs $steps $kb $nk $pat $stmt $ps) (let $r (collapse (pln-qi $steps $kb $nk $pat $stmt $ps)) (let $_ (add-atom &self (pln-eff-pending $rq $g $effs)) (let $_2 (if (or (== $last -1) (not (== (collapse (match &self (pln-ingested $last) t)) ()))) (pln-eff-flush $g) done) (superpose $r)))))',
        '(= (pln-eff-flush $i) (let $l (collapse (match &self (pln-eff-pending $rq $g $effs) ($rq $g $effs))) (pln-eff-fl $i $l)))',
        '(= (pln-eff-fl $i $l) (if (== $l ()) done (let ($rq $g $effs) (car-atom $l) (let $_ (if (and (<= $g $i) (== (collapse (match &self (pln-eff-done $rq) t)) ())) (let $d (add-atom &self (pln-eff-done $rq)) (pln-wset $effs)) done) (pln-eff-fl $i (cdr-atom $l))))))'])
    LZU = '''(= (pln-ingest-upto $i $ps)
   (if (== $ps ()) done
       (let $_ (pln-ingest-group $i (car-atom $ps)) (pln-ingest-upto (+ $i 1) (cdr-atom $ps)))))'''
    LZE = '''(= (pln-ingest-upto $i $ps)
   (if (== $ps ()) (pln-eff-flush $i)
       (let $_0 (pln-eff-flush $i) (let $_ (pln-ingest-group $i (car-atom $ps)) (pln-ingest-upto (+ $i 1) (cdr-atom $ps))))))'''
    assert t.count(LZU) == 1, 'pln-ingest-upto definition not found once'
    t = t.replace(LZU, LZE)
open(pref + '.replay.metta', 'w').write(t.replace(';;REPLAY_DEFS', body, 1))
print('replay', need, 'defs')
if len(sys.argv) > 3: open(sys.argv[3], 'w').write(''.join(x + '\n' for x in exp))
