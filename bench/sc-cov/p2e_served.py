#!/usr/bin/env python3
"""p2e_served.py ACCEPT_OUT IMG EXPDIR CMP_TSV REFDIR OUT_TSV NAME... : which suite ids the LIVE 1a router serves natively.
Counted from the router's own runs, never from the exporter (p2d: same rules as P2C's p2c_served.py; the router is
accept_p2d.sh, whose cold-gate KEEP and COSTREF lines give the keep reasons, and a query kept on the chainer as a
writer is reported with its writer reason from PREFIX.closedq.log / openq.log / writeq.log):
  1. file level (accept.sh log): every round's GATE replay_vs_plain=PASS and capture_expanded_vs_plain=EQ, the C key check
     HIT in round 1, and no KEEP marker (accept.sh keeps a file on the chainer after round 1 for gate, key, cost or
     'no native answer'). A kept file serves nothing natively.
  2. query level (diagnostic run, outside the timed arms): the served replay file plus one trailing directive that prints
     the router's fallback markers (pln-fell-back, pln-partial, pln-stream-refused, pln-open), run with CETTA_PLN_TRACE=1
     (the in-process kernel logs every lookup: '(pln-trace answers NK STMT -> n qi Q)'). Structural check: the diagnostic
     stdout minus its last line must equal the plain run's stdout byte for byte, else the file is not counted.
     A router query is served natively iff it is a pln-qi query, its kernel lookup returned n > 0, and no fallback marker
     names its (kb, statement).
  3. id mapping: the router query's snapshot key kb@qN names the exporter's query N = row N of REFDIR/STEM.ids; the map's
     statement for query N must equal the router's statement (else 'misaligned', not counted).
     p2e (order item 3): a router query without a snapshot key (closed-query fallbacks, open queries, constant proof
     terms) is tied to the exporter's id by (kb, statement) in program order: the first exporter query after the last
     tied one whose KB and statement (variables renamed) equal the router query's. P2D tied it by position, which shifted
     every later id when the router had a query the exporter does not count (a query nested in
     (not (== (collapse ...) ())), for example). A router query with no such exporter query is listed as 'unmatched'.
     Everything else is P2C's rule. File-level keep reasons come from accept_p2e.sh's KEEP / COSTDEC / VERIFY lines.
Gap per id (from the python export in EXPDIR/STEM.{dag,map}, nodes reachable from the query's roots): P9 if an F or U node,
P5 if a J node or an And goal (pool label / And statement), P7 if a cpu leaf, else base (p2a forms).
Writes OUT_TSV: id, gap, kernel status (cmp tsv), served yes/no, reason. Prints totals.
env: CETTA_DIAG_TMO (default 600)."""
import sys, os, re, subprocess, collections, json
OUT, IMG, EXPD, CMP, REF, OTSV = [os.path.abspath(x) for x in sys.argv[1:7]]; NAMES = sys.argv[7:]
X = os.path.join(IMG, 'examples')
def cv(s):
    ids = {}
    return re.sub(r'\$[A-Za-z0-9_]+', lambda m: ids.setdefault(m.group(0), '$V%d' % len(ids)), ' '.join(s.split()))
log = open(os.path.join(OUT, 'log.txt')).read().split('\n')
cmp = {}
for l in open(CMP):
    t = l.rstrip('\n').split('\t'); cmp[t[0]] = t
def tops(s):
    out = []; i = 0; n = len(s)
    while i < n:
        if s[i] == ';':
            j = s.find('\n', i); i = n if j < 0 else j; continue
        if s[i] in '!(':
            st = i; k = i + 1 if s[i] == '!' else i; d = 0
            while k < n:
                c = s[k]
                if c == '"':
                    k += 1
                    while k < n and s[k] != '"': k += 2 if s[k] == '\\' else 1
                elif c == '(': d += 1
                elif c == ')':
                    d -= 1
                    if d == 0: break
                k += 1
            out.append(s[st:k + 1]); i = k + 1; continue
        i += 1
    return out
def term_end(s, i):
    if s[i] == '(':
        d = 0
        for k in range(i, len(s)):
            if s[k] == '"':
                continue
            if s[k] == '(': d += 1
            elif s[k] == ')':
                d -= 1
                if d == 0: return k + 1
        return len(s)
    k = i
    while k < len(s) and s[k] not in ' ()' and not s[k].isspace(): k += 1
    return k
def args(s, i, n):
    # n whitespace-separated terms starting at s[i]
    r = []
    for _ in range(n):
        while s[i].isspace(): i += 1
        e = term_end(s, i); r.append(s[i:e]); i = e
    return r
def gap_of(stem, qi):
    dag = os.path.join(EXPD, stem + '.dag'); mp = os.path.join(EXPD, stem + '.map')
    if not os.path.exists(dag): return '?'
    D = {}; Q = {}
    for l in open(dag):
        t = l.split()
        if not t or t[0] == 'N': continue
        if t[0] == 'Q': Q[int(t[1])] = [int(x) for x in t[3:3 + int(t[2])]]; continue
        op = t[0]; i = int(t[1])
        if op == 'L': ch = []
        elif op in 'MCVW': ch = [int(t[2])]
        elif op == 'U': ch = [int(t[2]), int(t[3]), int(t[4])]
        elif op == 'P': ch = [int(t[2]), int(t[3])]
        else: ch = [int(x) for x in t[3:3 + int(t[2])]]
        D[i] = (op, ch)
    lab = {}; qst = {}
    for l in open(mp):
        m = re.match(r'^Q (\d+) (\S+) (.*?) exp ', l)
        if m: qst[int(m.group(1))] = m.group(3); continue
        m = re.match(r'^(\d+) (.*?)(?: = (.*))?$', l.rstrip('\n'))
        if m: lab[int(m.group(1))] = m.group(2)
    seen = set(); st = list(Q.get(qi, [])); ops = set(); cpu = False; pool = False
    while st:
        i = st.pop()
        if i in seen or i not in D: continue
        seen.add(i); op, ch = D[i]; ops.add(op)
        if op == 'L' and lab.get(i, '').startswith('cpu'): cpu = True
        if lab.get(i, '').startswith('pool '): pool = True
        st += ch
    g = []
    if ops & set('FU'): g.append('P9')
    if 'J' in ops or pool or qst.get(qi, '').startswith('(And '): g.append('P5')
    if cpu: g.append('P7')
    return '+'.join(g) if g else 'base'
rows = []; tot = collections.Counter()
for n in NAMES:
    stem = n[4:] if n.startswith('e2e_') else n
    ids = [l.rstrip('\n').split('\t') for l in open(os.path.join(REF, stem + '.ids'))] if os.path.exists(os.path.join(REF, stem + '.ids')) else []
    gates = [l.split() for l in log if l.startswith('GATE %s ' % n)]
    keep = any(l.startswith('KEEP %s ' % n) for l in log)
    sig1 = [l for l in log if l.startswith('%s replay r1 ' % n)]
    hit1 = bool(sig1) and 'sigst=HIT' in sig1[-1]
    gate_ok = bool(gates) and all(g[3] == 'replay_vs_plain=PASS' and g[4] in ('capture_expanded_vs_plain=EQ', 'capture_expanded_vs_plain=-') for g in gates)
    file_reason = None
    if not gate_ok:
        file_reason = 'file gate FAIL'
        # p2c: say why (first replay line that differs from the plain run, or the plain run's own exit status)
        pl = [l for l in log if l.startswith('%s plain r1 ' % n)]
        if pl and ' rc=0 ' not in pl[-1]: file_reason += ' (plain program itself exits non-zero: %s)' % re.search(r'rc=\S+', pl[-1]).group(0)
        else:
            try:
                a = open(os.path.join(OUT, 'o', '%s.plain.r1.out' % n)).read().split('\n'); b = open(os.path.join(OUT, 'o', '%s.replay.r1.out' % n)).read().split('\n')
                k = next((i for i in range(max(len(a), len(b))) if (a[i] if i < len(a) else None) != (b[i] if i < len(b) else None)), None)
                if k is not None: file_reason += ' (first differing output line %d: replay %r, plain %r)' % (k + 1, (b[k] if k < len(b) else '<end>')[:160], (a[k] if k < len(a) else '<end>')[:160])
            except OSError: pass
    elif any(l.startswith('KEEP %s after cold' % n) for l in log): file_reason = 'cold gate failed, plain output printed and file kept on chainer: ' + next((l for l in log if l.startswith('COLDGATE %s ' % n)), '')
    elif keep or not hit1:
        # which accept.sh keep rule fired (same order of checks as accept.sh)
        cold = next((l for l in log if l.startswith('COLD %s ' % n)), '')
        cap = re.search(r'capture_ms=(\d+)', cold); rp = re.search(r' ms=(\d+) sig_ms=(\d+)', sig1[-1]) if sig1 else None
        gl = open(os.path.join(OUT, 'o', n + '.gen.log')).read() if os.path.exists(os.path.join(OUT, 'o', n + '.gen.log')) else ''
        cg = next((l for l in log if l.startswith('COLDGATE %s ' % n)), '')
        cr = next((l for l in log if l.startswith('COSTREF %s ' % n)), '')
        cm = re.search(r'capture_ms=(\d+) plain_r1_ms=(\d+) ref_ms=(\d+) replay_plus_key_ms=(\d+)', cr)
        kl = [l for l in log if l.startswith('KEEP %s ' % n)]; kl = kl[0] if kl else ''
        cd = [l for l in log if l.startswith('COSTDEC %s ' % n)]; cd = cd[-1] if cd else ''
        vm = any(l.startswith('VERIFY %s result=DIFF' % n) for l in log)
        if vm: file_reason = 'background verification DIFF: replay and key dropped, kept on chainer until next version'
        elif any(l.startswith('KEEP %s after cold' % n) for l in log): file_reason = 'cold gate failed, plain output printed and file kept on chainer: ' + cg
        elif 'before probation' in kl: file_reason = 'file kept on chainer: ' + kl.split('(', 1)[1].rstrip(')')
        elif 'cost' in kl: file_reason = 'file kept on chainer: cost gate (%s): %s' % (kl.split('(', 1)[1].rstrip(')'), ' '.join(cd.split()[3:]))
        elif kl: file_reason = 'file kept on chainer: ' + kl
        elif not hit1: file_reason = 'file key not HIT'
        elif re.search(r'kept 0( |$)|queries 0( |$)', gl, re.M): file_reason = 'file kept on chainer after r1: no native answer possible (no proof facts or no queries)'
        elif cm and int(cm.group(4)) >= int(cm.group(3)):
            file_reason = 'file kept on chainer after r1: cost (replay+key %s ms >= %s ms = min(capture %s, plain r1 %s))' % (cm.group(4), cm.group(3), cm.group(1), cm.group(2))
        else: file_reason = 'file kept on chainer after r1'
    # router queries in the served replay file, in order
    rp = os.path.join(X, 'acc_%s.replay.metta' % n); rq = []
    if os.path.exists(rp):
        src = open(rp).read()
        for f in tops(src):
            if not f.startswith('!'): continue
            for m in re.finditer(r'\((pln-qi|pln-qo|pln-qraw|pln-qi-full-fallback|pln-qi-eff) ', f):
                k = m.group(1); i = m.end()
                if k == 'pln-qi': a = args(f, i, 5); rq.append(('qi', a[1], a[2], a[4]))
                elif k == 'pln-qi-eff': a = args(f, i, 9); rq.append(('qi', a[5], a[6], a[8]))   # p2d: (pln-qi-eff RQ G LAST EFFS STEPS KB NK PAT STMT PS), writer served natively, effect replayed
                elif k == 'pln-qi-full-fallback': a = args(f, i, 4); rq.append(('qc', a[1], None, a[3]))
                elif k == 'pln-qo': a = args(f, i, 4); rq.append(('qo', a[1], None, a[3]))
                else:
                    # p2e: (pln-qraw STEPS KB (: PROOF STMT TV) ...): keep the statement so the query can be tied to its id
                    a = args(f, i, 3); pt = a[2]; st_ = None
                    if pt.startswith('(:'):
                        try: st_ = args(pt[1:-1], 1, 2)[1]   # (: PROOF STMT TV) -> STMT
                        except Exception: st_ = None
                    rq.append(('qraw', a[1], None, st_))
    # proto2 / openq reasons
    p2e = open(os.path.join(OUT, 'o', n + '.proto2.err')).read() if os.path.exists(os.path.join(OUT, 'o', n + '.proto2.err')) else ''
    oq = {}
    op_ = os.path.join(X, 'acc_%s.openq.log' % n)
    if os.path.exists(op_):
        for l in open(op_):
            m = re.match(r'^OPENQ \d+ rq=(\d+) \S+ .*? (SERVE|FALLBACK) kernel=\d+ chainer=\d+ (.*)$', l.rstrip('\n'))
            if m: oq[int(m.group(1))] = (m.group(2), m.group(3))
    cq = {}
    cp_ = os.path.join(X, 'acc_%s.closedq.log' % n)
    if os.path.exists(cp_):
        for l in open(cp_):
            m = re.match(r'^CLOSEDQ \d+ rq=(\d+) \S+ .*? (SERVE|FALLBACK) (.*)$', l.rstrip('\n'))
            if m: cq[int(m.group(1))] = (m.group(2), m.group(3))
    wq_ = os.path.join(X, 'acc_%s.writeq.log' % n)
    if os.path.exists(wq_):
        for l in open(wq_):
            m = re.match(r'^WRITEQ defq rq=(\d+) \S+ .*? writer=yes (.*)$', l.rstrip('\n'))
            if m: cq.setdefault(int(m.group(1)), ('FALLBACK', 'kept on the chainer: ' + m.group(2)))
    trace = {}; marks = set(); diag_ok = False
    if file_reason is None and os.path.exists(rp):
        dg = os.path.join(X, 'acc_%s.diag.metta' % n)
        open(dg, 'w').write(open(rp).read() + '\n!(pln-diag (collapse (match &self (pln-fell-back $k $s) (fb $k $s))) (collapse (match &self (pln-partial $k $s $a $b) (pa $k $s))) (collapse (match &self (pln-stream-refused $k $s $a $b) (sr $k $s))) (collapse (match &self (pln-open $k $s) (op $k $s))))\n')
        env = dict(os.environ, CETTA_PETTA_SEARCH_MACHINE='1', CETTA_PLN_TRACE='1')
        r = subprocess.run(['timeout', os.environ.get('CETTA_DIAG_TMO', '600'), './cetta', '--lang', 'petta', '--profile', 'extended', '--space-engine', 'native', dg],
                           cwd=IMG, env=env, capture_output=True, text=True)
        out = r.stdout.split('\n')
        if out and out[-1] == '': out = out[:-1]
        plain = open(os.path.join(OUT, 'o', '%s.plain.r1.out' % n)).read().split('\n')
        if plain and plain[-1] == '': plain = plain[:-1]
        diag_ok = r.returncode == 0 and out[:-1] == plain and bool(out) and out[-1].startswith('(pln-diag ')
        open(os.path.join(OUT, 'o', '%s.diag.out' % n), 'w').write(r.stdout); open(os.path.join(OUT, 'o', '%s.diag.err' % n), 'w').write(r.stderr)
        for l in r.stderr.split('\n'):
            m = re.match(r'^\(pln-trace answers (\S+) (.*) -> (-?\d+) qi (-?\d+)\)$', l)
            if m: trace.setdefault(m.group(1), []).append(int(m.group(3)))
        if diag_ok:
            for m in re.finditer(r'\((fb|pa|sr|op) (\S+) ', out[-1]):
                s = out[-1]; i = m.end(); e = term_end(s, i); marks.add((m.group(2), cv(s[i:e])))
        else: file_reason = 'diagnostic run differs from plain (structural check failed)'
    served_q = {}
    for j, (k, kb, nk, st) in enumerate(rq):
        qn = None
        if nk and '@q' in nk: qn = int(nk.rsplit('@q', 1)[1])
        served_q[j] = (k, kb, nk, st, qn)
    # map from exporter qi -> router query
    by_qi = {}; how = {}
    mstmt = {}; mkb = {}
    mp = os.path.join(EXPD, stem + '.map')
    if os.path.exists(mp):
        for l in open(mp):
            m = re.match(r'^Q (\d+) (\S+) (.*?) exp ', l)
            if m: mstmt[int(m.group(1))] = m.group(3); mkb[int(m.group(1))] = m.group(2).split('@')[0]
    nexp = max(len(ids), max(mstmt) + 1 if mstmt else 0); p = 0; unmatched = []
    for j in sorted(served_q):
        k, kb, nk, st, qn = served_q[j]
        if qn is not None: q = qn; how[q] = 'qkey'
        else:
            q = next((i for i in range(p, nexp) if i in mstmt and i not in by_qi and mkb.get(i) == kb and st is not None and cv(mstmt[i]) == cv(st)), None)
            if q is None: unmatched.append((j, k, kb, (st or '')[:80])); continue
            how[q] = 'stmt'
        by_qi.setdefault(q, []).append((j, k, kb, nk, st)); p = max(p, q + 1)
    for u in unmatched: print('UNMATCHED %s router query %d (%s %s %s): no exporter id' % (stem, u[0], u[1], u[2], u[3]))
    for qi, row in enumerate(ids):
        sid = row[0]; c = cmp.get(sid, [sid, '?']); ex = c[1] == 'exact'; g = gap_of(stem, qi)
        served = False; why = ''
        cands_ = by_qi.get(qi, [])
        if file_reason: why = file_reason
        elif not cands_: why = 'no router query for this id (not rewritten)'
        else:
            j, k, kb, nk, st = cands_[0]
            if len(cands_) > 1: why = 'several router queries map to this id'
            elif st is not None and qi in mstmt and cv(mstmt[qi]) != cv(st): why = 'misaligned (router stmt != map stmt)'
            elif k == 'qraw': why = 'constant proof term: kept on chainer (pln-qraw)'
            elif k == 'qc': why = 'closed query refused on capture: ' + cq.get(j, ('', 'closed-query check'))[1]
            elif k == 'qo': why = 'open query kept on chainer: ' + (oq.get(j, ('', 'open-query rule'))[1])
            else:
                tr = trace.get(nk, [])
                if not tr: why = 'kernel lookup not reached at run time'
                elif max(tr) <= 0:
                    m = re.search(r'^(NOANS|TIE|NOPROOF) %d[ :].*$' % qi, p2e, re.M)
                    why = 'kernel lookup returned %d%s' % (max(tr), ('; ' + m.group(0)[:120]) if m else '')
                elif (kb, cv(st)) in marks: why = 'run-time fallback marker (guard/proof fact missing or partial stream)'
                else: served = True; why = 'native'
            if how.get(qi) == 'stmt': why += ' [tied by statement]'
        rows.append((sid, g, c[1], 'yes' if served else 'no', why))
        tot[('served' if served else 'not') + ('_exact' if ex else '_other')] += 1
with open(OTSV, 'w') as f:
    for r in rows: f.write('\t'.join(r) + '\n')
ex = [r for r in rows if r[2] == 'exact']
print('kernel-exact ids: %d; live-served natively: %d' % (len(ex), sum(1 for r in ex if r[3] == 'yes')))
by = collections.defaultdict(lambda: [0, 0])
for r in ex: by[r[1]][0] += 1; by[r[1]][1] += r[3] == 'yes'
for g in sorted(by): print('  gap %-8s exact %3d served %3d' % (g, by[g][0], by[g][1]))
oth = [r for r in rows if r[2] != 'exact' and r[3] == 'yes']
print('served ids that are not kernel-exact in the suite table: %d %s' % (len(oth), ' '.join(r[0] for r in oth)))
