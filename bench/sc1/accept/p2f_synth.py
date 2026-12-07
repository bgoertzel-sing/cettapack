#!/usr/bin/env python3
"""p2f (t-2026-12-07-cettapack-sc-p2f-edit-capture-skip): build a new program version's capture from the previous
version's capture plus the edit, without running the capture program (no whole-program chainer run).

A capture (gen_lazy.py PREF.capture.metta run through the chainer) prints, besides the program's own output:
  (cap J LIST)                    one line per static compileadd J: what the chainer printed for that form
  (capqc QX ...), (capq QX ...)   per closed / open routed query: the kernel's answers next to the chainer's
  (capw RQ ...), (capw-end RQ)    per routed query: what it changed in the chainer's cross-query state
mk_replay.py needs only these tag lines to write PREF.replay.metta. This script writes them for the new version.

cap lines (per-form memo; sc-inc finding: a cap line depends only on its own form, except with a specializing predicate,
which fe_check refuses):
  hit       the new form's token sequence equals a previous form's: the previous line, renumbered J
  tvpatch   the new form differs from exactly one unmatched previous form only in numeric literals inside its final TV term
            ((STV a b) / (CTV ..)), and that TV term, printed as the chainer prints numbers, occurs exactly once in the
            previous line: the previous line with that TV term replaced (no process at all)
  compile   otherwise: the form is compiled alone (preamble + that one form, a short cetta process with no query in it);
            counted and timed separately (P2F_COMPILE=0 refuses instead)
query lines (decisions carried from the previous version's capture):
  a new routed query is matched to a previous one by (kind, KB, statement, budget, occurrence). Its capq/capqc line is
  carried with the new index. Its capw lines (what it changed in the chainer's cross-query state, and the content after
  it, which mk_replay replays for a writer read later) are carried when (a) the previous capture shows no change by that
  query, or (b) nothing runs after it in the new version (mk_replay then does not use the content), or (c) every
  top-level form before the query's directive is unchanged (same tokens, same order), so the chainer state the query
  starts from and leaves is the previous version's. Otherwise they are dropped and mk_replay keeps the query on the
  chainer (write check not evaluated).
  An unmatched query (added or changed by the edit): a closed query that nothing runs after is served natively without a
  capture check (P2F_NEWQ=native, the default: fe_check's covered verdict says the kernel route covers the edited program;
  the line written is (capqc QX 1 1 p2f-unchecked p2f-unchecked) plus (capw-end RQ), which mk_replay reads as SERVE /
  no write; pln-qi still falls back by itself when the kernel has no answer or no proof fact). Every other unmatched query
  (open, inside a definition, something runs after it, or P2F_NEWQ=chainer) gets no line, and mk_replay keeps it on the
  chainer. The background verification compares the whole printed output with the plain run in every case.
The new version is answered from the replay and verified in the background against the plain program (accept_p2f.sh);
nothing here is trusted beyond that: a HIT needs the verification EQ.

Guard (P2F_GUARD, default 'deletes'; 'none' turns it off). A carried capture check is evidence that the kernel and the
chainer agreed on the previous version's inputs. Measured on the fast-edit sets (evidence/p2f-2026-12-07, sets1 with the
guard off), that evidence did not carry over to two kinds of covered edits: a changed TV (the chainer orders disjunction
witnesses by TV and its last float digits differ from the kernel's at new values: existential_residual e1, e4) and an added
query (no check at all; the kernel answered where the chainer found nothing: machine_failure_inversion e19, e20). With the
guard, an edit that changes a form's TV (tvpatch or compile) or adds or changes a query (an unmatched routed query) is
refused here (exit 3, why=guard:...), and the router takes P2E's cold path. Pure deletions (forms removed, nothing added
or changed) take the P2F path. A wrong first answer stays possible in principle for them; the background verification
still catches it before any HIT.

p2g (t-2026-12-07-cettapack-sc-p2g-edit-fixes), P2G_DEPDROP (default 1; 0 = P2F's behaviour): a carried capq/capqc line is
the previous version's evidence that the kernel and the chainer agreed on that query. When a deleted form's proof name
(the NAME of !(compileadd KB (: NAME ...)), an atom or a compound term) occurs in that line (as a whole token sequence) (in the kernel's or the chainer's answers, i.e. the
previous answer was derived from the deleted form), the evidence says nothing about the new version: the line and the
query's capw lines are not carried, so mk_replay keeps that query on the chainer inside the replay (the answer path still
runs no capture and no whole-program plain run). Found on the P2G lineage sets: existential_residual, deleting
fidoRarelyChasesMilo, whose name was in both answers of the query (KnownWitnessDisjunction fido): the chainer's answer changed
(a new 0.0 witness disjunction), the kernel's did not, and the carried SERVE decision printed a wrong first answer (caught by
the verification, DIFF, no HIT). A dependence that leaves no name in the previous answers is not detected; the background
verification still checks every printed answer before any HIT.

usage: p2f_synth.py LINEAGE_DIR NEW_PREF NEW_PROG IMG OUT_CAPTURE  -> one JSON line (ok, counts, ms); exit 0 ok, 3 refused
LINEAGE_DIR (written by p2f_lineage.py when a version verified EQ): capture.out, forms.json (J -> form text), q.json
(the previous version's closedq/openq/writeq entries).
"""
import sys, os, re, json, time, subprocess
T0 = time.time(); R = dict(ok=False)
H = os.path.dirname(os.path.abspath(__file__))
def tokens(s):
    out = []; i = 0; n = len(s)
    while i < n:
        c = s[i]
        if c.isspace(): i += 1; continue
        if c in '()': out.append(c); i += 1; continue
        if c == '"':
            j = i + 1
            while j < n and s[j] != '"': j += 2 if s[j] == '\\' else 1
            out.append(s[i:j + 1]); i = j + 1; continue
        j = i
        while j < n and not s[j].isspace() and s[j] not in '()"': j += 1
        out.append(s[i:j]); i = j
    return out
def norm(s): return ' '.join(tokens(s))
def capforms(capmetta):
    """J -> compileadd form text, from gen_lazy's PREF.capture.metta lines !(pln-cap J (collapse FORM))"""
    t = open(capmetta).read(); F = {}
    for m in re.finditer(r'!\(pln-cap (\d+) \(collapse ', t):
        st = m.end(); d = 1; k = st
        while d:
            c = t[k]
            if c == '"':
                k += 1
                while t[k] != '"': k += 2 if t[k] == '\\' else 1
            elif c == '(': d += 1
            elif c == ')': d -= 1
            k += 1
        F[int(m.group(1))] = t[st:k - 1]
    return [F[j] for j in range(len(F))]
def num(t): return re.fullmatch(r'-?\d+(\.\d+)?([eE][-+]?\d+)?', t) is not None
def pnum(t):   # the chainer prints a float as its shortest round-trip repr (base-rate lines: 0.004074139260921738), ints as written
    return repr(float(t)) if ('.' in t or 'e' in t or 'E' in t) else t
def tvterm(tk):
    """token span [a, b) of the last element of the (: name stmt TV) term of a compileadd form"""
    try: i = tk.index(':') - 1
    except ValueError: return None
    if tk[i] != '(': return None
    d = 0; last = None; k = i
    while k < len(tk):
        if tk[k] == '(':
            if d == 1: last = k
            d += 1
        elif tk[k] == ')':
            d -= 1
            if d == 0: break
        elif d == 1: last = k
        k += 1
    if last is None or tk[last] != '(': return None
    d = 0; e = last
    while True:
        if tk[e] == '(': d += 1
        elif tk[e] == ')':
            d -= 1
            if d == 0: break
        e += 1
    return last, e + 1
def render(tk):   # tokens of a TV term, printed with the chainer's number format: (STV 1.0 0.9)
    s = ''
    for t in tk:
        t = pnum(t) if num(t) else t
        if t == ')': s += ')'
        elif s and not s.endswith('('): s += ' ' + t
        else: s += t
    return s
def tvpatch(old_f, new_f, old_line):
    a, b = tokens(old_f), tokens(new_f)
    if len(a) != len(b): return None
    dif = [i for i in range(len(a)) if a[i] != b[i]]
    if not dif or not all(num(a[i]) and num(b[i]) for i in dif): return None
    sp = tvterm(a)
    if sp is None or not all(sp[0] <= i < sp[1] for i in dif): return None
    o, nw = render(a[sp[0]:sp[1]]), render(b[sp[0]:sp[1]])
    if old_line.count(o) != 1: return None
    return old_line.replace(o, nw)
def capfile_lines(p):
    C = {}; Q = []
    for l in open(p, encoding='utf-8', errors='surrogateescape'):
        l = l.rstrip('\n')
        m = re.match(r'^\(cap (\d+) ', l)
        if m: C[int(m.group(1))] = l[m.end():-1]; continue
        if re.match(r'^\((capq|capqc|capw|capw-end) ', l): Q.append(l)
    return C, Q
def qkey(kind, q):
    m = re.match(r'^\(pln-qi (\S+) ', q['qi'])
    return (kind, q['kb'], norm(q['stmt']), m.group(1) if m else '?')
def qlist(pref):
    L = []
    for kind, suf in (('closed', '.closedq.json'), ('open', '.openq.json'), ('write', '.writeq.json')):
        if os.path.exists(pref + suf):
            for q in json.load(open(pref + suf)): L.append((kind, q))
    return L
def canon(e):
    m = {}
    return re.sub(r'\$V\d+', lambda v: m.setdefault(v.group(0), '$V%d' % len(m)), e)
def elems_(lst):   # the element splitter of mk_replay.elems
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
def wchanged(l, idc):
    """mk_replay.writer's rule for one capw line: did the query change this item?"""
    e = elems_(l)
    if len(e) != 6: return True
    k, n, a, b = e[2], e[3], e[4], e[5]
    if k == 'space':
        if a == '-': return True
        ea = sorted(canon(x) for x in (elems_(a) if a.startswith('(') else [a]))
        eb = sorted(canon(x) for x in (elems_(b) if b.startswith('(') else [b]))
        return ea != eb
    return n not in idc
def tops(s):   # gen_lazy.tops
    out = []; i = 0; n = len(s)
    while i < n:
        if s[i] == ';':
            j = s.find('\n', i); j = n if j < 0 else j; i = j; continue
        if s[i] == '!' or s[i] == '(':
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
def qdirs(prog):
    """per routed-query occurrence in program order: the index of its top-level directive (gen_lazy counts rq over every
    (query N KB (: ...)) in '!' directives, in order)"""
    T = tops(open(prog).read()); D = []
    for di, f in enumerate(T):
        if f.startswith('!') and '(query ' in f:
            D += [di] * len(re.findall(r'\(query\s+\d+\s+(?:\S+|\([^()]*\))\s+\(:', f))
    return T, D
def main(lin, npref, nprog, img, outp):
    pforms = json.load(open(os.path.join(lin, 'forms.json')))
    pcap, pq = capfile_lines(os.path.join(lin, 'capture.out'))
    if sorted(pcap) != list(range(len(pforms))): R['why'] = 'previous capture lines do not match its forms'; return 3
    nforms = capforms(npref + '.capture.metta') if os.path.exists(npref + '.capture.metta') else []
    # ---- cap lines ----
    pidx = {}
    for j, f in enumerate(pforms): pidx.setdefault(norm(f), []).append(j)
    used = set(); lines = {}; miss = []; R.update(forms=len(nforms), hit=0, tvpatch=0, compile=0, compile_ms=0)
    for j, f in enumerate(nforms):
        c = [k for k in pidx.get(norm(f), []) if k not in used]
        if c: used.add(c[0]); lines[j] = pcap[c[0]]; R['hit'] += 1
        else: miss.append(j)
    unused = [k for k in range(len(pforms)) if k not in used]; stale = []
    if os.environ.get('P2F_TVPATCH', '1') != '0':
        for j in list(miss):
            for k in unused:
                p = tvpatch(pforms[k], nforms[j], pcap[k])
                if p is not None: lines[j] = p; stale.append((j, pcap[k])); unused.remove(k); miss.remove(j); R['tvpatch'] += 1; break
    # p2g: proof names of the previous forms the new version no longer has (deleted forms)
    # a name is an atom (fidoDog) or a compound term ((bench-base-fact s1Bench 1 3)): kept as its space-joined token sequence
    DELN = set()
    for k in unused:
        tk = tokens(pforms[k])
        if ':' not in tk or tk.index(':') + 1 >= len(tk): continue
        i0 = tk.index(':') + 1; i1 = i0 + 1
        if tk[i0] == '(':
            d = 0; i1 = i0
            while i1 < len(tk):
                d += 1 if tk[i1] == '(' else -1 if tk[i1] == ')' else 0
                i1 += 1
                if d == 0: break
        DELN.add(' '.join(tk[i0:i1]))
    def cites(l): t = ' ' + ' '.join(tokens(l)) + ' '; return any(' ' + n + ' ' in t for n in DELN)
    DEP = os.environ.get('P2G_DEPDROP', '1') != '0'
    G = os.environ.get('P2F_GUARD', 'deletes')
    if G != 'none' and (R['tvpatch'] or miss): R['why'] = 'guard:changed_form(tvpatch=%d,compile=%d)' % (R['tvpatch'], len(miss)); return 3
    if miss:
        if os.environ.get('P2F_COMPILE', '1') == '0': R['why'] = 'forms need a compile: %s' % miss[:5]; return 3
        tf = tops(open(nprog).read())
        pre = [f for f in tf if not f.startswith('!(compileadd ') and '(query ' not in f]
        t1 = time.time()
        for j in miss:
            cm = os.path.join(img, 'examples', 'p2f_cx_%d_%d.metta' % (os.getpid(), j))
            open(cm, 'w').write('\n'.join(['(= (pln-cap $j $rs) (cap $j $rs))'] + pre + ['!(pln-cap %d (collapse %s))' % (j, nforms[j])]) + '\n')
            r = subprocess.run(['timeout', '600', './cetta', '--lang', 'petta', '--profile', 'extended', '--space-engine', 'native', cm],
                               cwd=img, capture_output=True, env=dict(os.environ, CETTA_PETTA_SEARCH_MACHINE='1'))
            os.remove(cm)
            got = [l for l in r.stdout.decode('utf-8', 'surrogateescape').split('\n') if l.startswith('(cap %d ' % j)]
            if r.returncode != 0 or len(got) != 1: R['why'] = 'form %d not compilable alone (rc %d)' % (j, r.returncode); return 3
            lines[j] = got[0][len('(cap %d ' % j):-1]; R['compile'] += 1
        R['compile_ms'] = round((time.time() - t1) * 1000)
    # ---- query lines ----
    P = json.load(open(os.path.join(lin, 'q.json'))); N = qlist(npref)
    pk = {}
    for kind, q in P: pk.setdefault(qkey(kind, q), []).append(q)
    model = json.load(open(npref + '.p2dmodel.json')) if os.path.exists(npref + '.p2dmodel.json') else {}
    idc = set(model.get('id_counters', []))
    PW = {}; PQX = {}
    for l in pq:
        if l.startswith('(capw '): PW.setdefault(int(l.split(' ', 2)[1]), []).append(l)
        elif l.startswith('(capw-end '): PW.setdefault(int(l[len('(capw-end '):-1]), []).append(l)
        else:
            m = re.match(r'^\((capq|capqc) (\d+) ', l); PQX.setdefault((m.group(1), int(m.group(2))), []).append(l)
    seen = {}; out = []; R.update(deleted_names=len(DELN), q_dep_dropped=0); DQ = []
    R.update(queries=len(N), q_carried=0, q_unmatched=0, q_native_unchecked=0, w_carried=0, w_carried_prefix=0, w_dropped=0, w_none=0)
    pp = os.path.join(lin, 'prog.metta'); PT, PD = qdirs(pp) if os.path.exists(pp) else ([], []); NT, ND = qdirs(nprog)
    def same_prefix(prq, nrq):
        if prq >= len(PD) or nrq >= len(ND): return False
        a, b = PT[:PD[prq]], NT[:ND[nrq]]
        return len(a) == len(b) and all(norm(x) == norm(y) for x, y in zip(a, b))
    for kind, q in N:
        k = qkey(kind, q); i = seen.get(k, 0); seen[k] = i + 1
        c = pk.get(k, [])
        if i >= len(c):
            R['q_unmatched'] += 1
            if G != 'none': R['why'] = 'guard:added_or_changed_query'; return 3
            if kind == 'closed' and not q.get('later', True) and os.environ.get('P2F_NEWQ', 'native') == 'native':
                out.append('(capqc %d 1 1 p2f-unchecked p2f-unchecked)' % q['qx']); out.append('(capw-end %d)' % q['rq']); R['q_native_unchecked'] += 1
            continue
        p = c[i]
        if kind in ('closed', 'open'):
            tag = 'capqc' if kind == 'closed' else 'capq'
            CL = PQX.get((tag, p['qx']), [])
            if DEP and DELN and any(cites(l) for l in CL):
                R['q_dep_dropped'] += 1; DQ.append('%s%d' % (tag, q['qx'])); continue   # p2g: kept on the chainer in the replay
            R['q_carried'] += 1
            for l in CL: out.append('(%s %d %s' % (tag, q['qx'], l.split(' ', 2)[2]))
        else: R['q_carried'] += 1
        wl = PW.get(p['rq'], [])
        if not wl: R['w_none'] += 1; continue
        ch = any(wchanged(l, idc) for l in wl if l.startswith('(capw '))
        pre = ch and q.get('later', True) and same_prefix(p['rq'], q['rq'])
        if not ch or not q.get('later', True) or pre:
            for l in wl: out.append('(capw-end %d)' % q['rq'] if l.startswith('(capw-end ') else '(capw %d %s' % (q['rq'], l.split(' ', 2)[2]))
            R['w_carried'] += 1; R['w_carried_prefix'] += 1 if pre else 0
        else: R['w_dropped'] += 1
    if DQ: R['dep_dropped'] = ','.join(DQ[:20])
    if os.environ.get('P2F_INJECT_STALE') == '1':
        # forced-mismatch test hook (accept_p2f.sh P2F_FORCE_MISMATCH): a covered edit whose answer change the reuse misses.
        # A TV-patched form keeps the previous version's line (stale); without one, one digit of the first cap line changes.
        if R['tvpatch'] and stale: j, l = stale[0]; lines[j] = l; R['injected'] = 'stale line for form %d' % j
        elif lines:
            m = re.search(r'\d', lines[0]); d = str((int(m.group(0)) + 1) % 10); lines[0] = lines[0][:m.start()] + d + lines[0][m.end():]; R['injected'] = 'digit in cap 0'
    with open(outp, 'w', encoding='utf-8', errors='surrogateescape') as o:
        for l in out: o.write(l + '\n')
        for j in range(len(nforms)): o.write('(cap %d %s)\n' % (j, lines[j]))
    R['ok'] = True; return 0
if __name__ == '__main__':
    try: rc = main(*sys.argv[1:6])
    except Exception as ex: R['why'] = 'error: %s: %s' % (type(ex).__name__, str(ex)[:200]); rc = 3
    R['ms'] = round((time.time() - T0) * 1000)
    print(json.dumps(R)); sys.exit(rc)
