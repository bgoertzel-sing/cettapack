#!/usr/bin/env python3
"""p3b_w134.py -- P3B version of p3a_w134.py: the w1/w3/w4 certificates now carry both references and are checked with
coverage. Pass 1 emits as P3A did and matches the targets; pass 2 re-emits with the matched chainer references (--refs)
and the in-process kernel's own answer list as the served reference (--served-witness 1), and the replayer runs with
--coverage all (every query of the pack's DAG must be certified; these packs have no router replay file) and with the
references required (its default). Certificates for the 38 answers of P3A acceptance 1.
usage: p3a_w134.py OUTDIR IMG TCC TCERT PLAINDIR W4PROG
  IMG       the router image (cetta, PeTTaChainer, tv_formulas.metta, examples/ with the w1 programs and s0_w3_benchgen)
  PLAINDIR  plain chainer outputs NAME.plain.r1.out of the w1 programs (the 1a run): the printed reference values
  W4PROG    s1_w4.metta (the S1 w4 file, sha 45a0711a)
Targets: w1 = the 15 native answers S2 counted (bench/s2/eq/w1t3/cmp.log, TV-EQ lines: example, statement), matched in
query order to certified answers with that statement; reference = a TV the chainer printed for that statement in the
plain run. w3 = its 3 queries; reference = bench/s2/eq/timing/w3_chainer_answers.txt (the chainer's answers). w4 = its 20
queries; reference = the S1 kernel2 answers (evidence/s1-2026-12-01/w4k_r3/kernel/r1/w4.out), which S1 found bit-exact
to the chainer in 3 of 3 rounds (the chainer stdout itself was kept only as a sha256).
Writes OUTDIR/answers.tsv, OUTDIR/packs.tsv and prints a summary (P3A_W134 ... exit 0 iff 38/38)."""
import sys, os, re, json, subprocess, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT, IMG, TCC, TCERT, PLAIN, W4 = sys.argv[1:7]
os.makedirs(OUT, exist_ok=True)
REG = os.path.join(ROOT, 'bench/sc1/contracts/registry.txt'); TV = os.path.join(IMG, 'tv_formulas.metta'); X = os.path.join(IMG, 'examples')
deny = os.path.join(OUT, 'deny.txt')
open(deny, 'w').write(''.join(open(os.path.join(ROOT, 'bench/s2/inproc', f)).read() for f in ('search_dep.txt', 'search_dep_s2.txt')))
def cv(s):
    ids = {}
    s = ' '.join(re.findall(r'"(?:[^"\\]|\\.)*"|\(|\)|[^\s()]+', s)).replace('( ', '(').replace(' )', ')')
    return re.sub(r'\$[A-Za-z0-9_]+', lambda m: '$V%d' % ids.setdefault(m.group(0), len(ids)), s)
def pack(prog, name):
    c = os.path.join(OUT, 'ccache')
    r = subprocess.run([TCC, 'cc', prog, c, '--kernel', os.path.join(IMG, 'cetta'), '--chainer', IMG, '--tvlib', TV, '--deny', deny,
                        '--decl', REG, '--require', 'ordered-stream', '--use', 'closed', '--memo', os.path.join(OUT, 'memo')], capture_output=True, text=True)
    t = r.stdout.split()
    if len(t) < 5: raise SystemExit('t_cc failed for %s: %s %s' % (name, r.stdout, r.stderr))
    return os.path.dirname(t[4])
ENTRY = {}
def cert(entry, prog, name, refs=None):
    cp = os.path.join(OUT, name + '.cert.json'); t0 = time.time(); ENTRY[name] = (entry, prog)
    extra = []
    if refs is not None:
        rp = os.path.join(OUT, name + '.refs.json'); json.dump({str(k): v for k, v in refs.items()}, open(rp, 'w'), indent=1)
        extra = ['--refs', rp, '--served-witness', '1']
    e = subprocess.run([sys.executable, os.path.join(HERE, 'p3a_emit.py'), '--tcert', TCERT, '--registry', REG, '--tvlib', TV, '--entry', entry,
                        '--program', prog, '--name', name, '--out', cp] + extra, capture_output=True, text=True); te = (time.time() - t0) * 1000
    t0 = time.time()
    r = subprocess.run([sys.executable, os.path.join(HERE, 'p3a_replay.py'), cp, '--entry', entry, '--registry', REG, '--tvlib', TV, '--coverage', 'all'] + ([] if refs is not None else ['--refs', 'none']), capture_output=True, text=True)
    tr = (time.time() - t0) * 1000
    return cp, e.stdout.strip().split('\n')[-1], r.stdout.strip().split('\n')[-1], te, tr
def refs_of(targets, src):
    """pass 2 input: per query, the reference of each certified answer in answer order (j)"""
    out = {}
    for a, ref in targets:
        if a is None or ref is None: continue
        lst = out.setdefault(a['qi'], {})
        lst[a['j']] = [ref[0], ref[1], src]
    return {q: [d[j] for j in sorted(d)] for q, d in out.items() if sorted(d) == list(range(len(d)))}
def stv(s): return [(float(a), float(b)) for a, b in re.findall(r'\(STV ([-0-9.eE]+) ([-0-9.eE]+)\)', s)]
def printed(path):
    """statement -> TVs the chainer printed for it as (: PROOF STMT (STV s c)) in the plain output"""
    out = {}
    for line in open(path, errors='replace'):
        for m in re.finditer(r'\(: ', line):
            i = m.end(); d = 0; k = i
            # skip the proof term
            def term(i):
                if line[i] == '(':
                    d = 0
                    for k in range(i, len(line)):
                        if line[k] == '(': d += 1
                        elif line[k] == ')':
                            d -= 1
                            if d == 0: return k + 1
                    return len(line)
                k = i
                while k < len(line) and line[k] not in ' ()': k += 1
                return k
            try:
                e1 = term(i); s0 = e1 + 1; e2 = term(s0); t0 = e2 + 1; e3 = term(t0)
                st, tv = line[s0:e2], line[t0:e3]
                v = stv(tv)
                if v: out.setdefault(cv(st), []).append(v[0]); FULL.setdefault(cv(st), []).append(v)
            except IndexError: pass
    return out
rows = []; packs = []; dups = []; FULL = {}; EXTRA = []
def emit_rows(wl, ex, targets, c, refsrc, vr):
    for ti, (a, ref) in enumerate(targets):
        if a is None: rows.append([wl, ex, ti, '-', '-', '-', '-', '-', '-', 'NO_ANSWER', vr]); continue
        tv = (float.fromhex(a['tv'][0]), float.fromhex(a['tv'][1]))
        ok = ref is not None and tv == ref
        rows.append([wl, ex, ti, a['qi'], a['j'], (a.get('bound') or a['stmt'])[:90], repr(tv[0]), repr(tv[1]), '-' if ref is None else '%r %r' % ref, 'EQ' if ok else 'DIFF', vr])
# ---- w1
cmp = [l.split(None, 3) for l in open(os.path.join(ROOT, 'bench/s2/eq/w1t3/cmp.log')) if ' TV-EQ ' in l]
w1 = {}
for ex, kind, _, st in cmp: w1.setdefault(ex, []).append(st.strip())
for ex, sts in w1.items():
    prog = os.path.join(X, ex + '.metta'); e = pack(prog, ex); cp, el, rl, te, tr = cert(e, prog, ex)
    c = json.load(open(cp)); pr = printed(os.path.join(PLAIN, ex + '.plain.r1.out'))
    used = set(); targets = []
    for st in sts:
        m = lambda a: not a['empty'] and (cv(a.get('bound') or '') == cv(st) or cv(a['stmt']) == cv(st))
        a = next((a for a in c['answers'] if id(a) not in used and m(a)), None)
        if a is None:   # S2 counted this statement's answer twice (its R1Q DAG had two roots with one TV); same answer
            a = next((a for a in c['answers'] if m(a)), None)
            if a is not None: dups.append((ex, st))
        if a is not None: used.add(id(a))
        tv = (float.fromhex(a['tv'][0]), float.fromhex(a['tv'][1])) if a else None
        refs = pr.get(cv(st), [])
        targets.append((a, tv if tv in refs else (refs[0] if refs else None)))
    # answers beyond S2's targets: the second STV of an implication's CTV (answer j=1 of the same query); its reference is
    # the second STV of the CTV the chainer printed whose first STV is the reference of answer j=0
    FULL.clear(); printed(os.path.join(PLAIN, ex + '.plain.r1.out'))
    got = {(a['qi'], a['j']) for a, ref in targets if a is not None}
    ref0 = {a['qi']: ref for a, ref in targets if a is not None and a['j'] == 0 and ref is not None}
    for b in c['answers']:
        if b['empty'] or (b['qi'], b['j']) in got or b['qi'] not in ref0: continue
        st = b.get('bound') or b['stmt']
        ent = [v for v in FULL.get(cv(st), []) + FULL.get(cv(b['stmt']), []) if len(v) > b['j'] and v[0] == ref0[b['qi']]]
        if ent: targets.append((b, ent[0][b['j']])); EXTRA.append((ex, b['qi'], b['j']))
    cp, el, rl, te, tr = cert(e, prog, ex, refs_of(targets, 'the chainer printed this TV for the statement (1a plain run %s.plain.r1.out; answer j>0: the j-th STV of the printed CTV)' % ex))
    c2 = json.load(open(cp)); targets = [(next((b for b in c2['answers'] if a is not None and b['qi'] == a['qi'] and b['j'] == a['j'] and not b['empty']), None), ref) for a, ref in targets]
    vr = rl.split()[1]; packs.append(['w1', ex, el, rl, '%.0f' % te, '%.0f' % tr, len(c2['answers'])])
    emit_rows('w1', ex, targets, c2, 'plain', vr)
# ---- w3
prog = os.path.join(X, 's0_w3_benchgen.metta'); e = pack(prog, 'w3'); cp, el, rl, te, tr = cert(e, prog, 's0_w3_benchgen'); c = json.load(open(cp))
refs = [stv(l)[-1] for l in open(os.path.join(ROOT, 'bench/s2/eq/timing/w3_chainer_answers.txt')) if stv(l)]
ans = [a for a in c['answers'] if not a['empty']]
cp, el, rl, te, tr = cert(e, prog, 's0_w3_benchgen', refs_of([(ans[i] if i < len(ans) else None, refs[i]) for i in range(len(refs))], 'bench/s2/eq/timing/w3_chainer_answers.txt'))
c = json.load(open(cp)); ans = [a for a in c['answers'] if not a['empty']]
packs.append(['w3', 's0_w3_benchgen', el, rl, '%.0f' % te, '%.0f' % tr, len(c['answers'])])
emit_rows('w3', 's0_w3_benchgen', [(ans[i] if i < len(ans) else None, refs[i]) for i in range(len(refs))], c, 'w3_chainer_answers', rl.split()[1])
# ---- w4
e = pack(W4, 'w4'); cp, el, rl, te, tr = cert(e, W4, 's1_w4'); c = json.load(open(cp))
refs = [stv(l.replace('(STV 1 ', '(STV 1.0 '))[-1] for l in open(os.path.join(ROOT, 'evidence/s1-2026-12-01/w4k_r3/kernel/r1/w4.out')) if 'STV' in l]
ans = [a for a in c['answers'] if not a['empty']]
cp, el, rl, te, tr = cert(e, W4, 's1_w4', refs_of([(ans[i] if i < len(ans) else None, refs[i]) for i in range(len(refs))], 'S1 kernel2 answers, bit-exact to the chainer in S1 3/3 (evidence/s1-2026-12-01/w4k_r3/kernel/r1/w4.out)'))
c = json.load(open(cp)); ans = [a for a in c['answers'] if not a['empty']]
packs.append(['w4', 's1_w4', el, rl, '%.0f' % te, '%.0f' % tr, len(c['answers'])])
emit_rows('w4', 's1_w4', [(ans[i] if i < len(ans) else None, refs[i]) for i in range(len(refs))], c, 'S1 kernel2 (bit-exact to chainer)', rl.split()[1])
with open(os.path.join(OUT, 'answers.tsv'), 'w') as f:
    f.write('workload\texample\ttarget\tqi\tj\tstatement\ts\tc\treference\tbit_exact\treplay\n')
    for r in rows: f.write('\t'.join(map(str, r)) + '\n')
with open(os.path.join(OUT, 'refs.tsv'), 'w') as f:
    f.write('example\tnonempty_answers\tserved\tchainer\tcoverage_replay\n')
    for p in packs:
        cc = json.load(open(os.path.join(OUT, p[1] + '.cert.json'))); A = [x for x in cc['answers'] if not x['empty']]
        f.write('%s\t%d\t%d\t%d\t%s\n' % (p[1], len(A), sum('served' in x for x in A), sum('chainer' in x for x in A), p[3]))
with open(os.path.join(OUT, 'packs.tsv'), 'w') as f:
    f.write('workload\texample\temit\treplay\temit_ms\treplay_ms\tcertified_answers\n')
    for p in packs: f.write('\t'.join(map(str, p)) + '\n')
for w in ('w1', 'w3', 'w4'):
    rs = [r for r in rows if r[0] == w]
    print('P3B_W134 %s targets=%d bit_exact_vs_reference=%d replay_accept=%d' % (w, len(rs), sum(1 for r in rs if r[9] == 'EQ'), sum(1 for r in rs if r[10] == 'ACCEPT')))
ok = sum(1 for r in rows if r[9] == 'EQ' and r[10] == 'ACCEPT')
print('P3B_W134 w1 targets matched to an answer already matched (S2 counted it twice): %d %s' % (len(dups), dups))
with open(os.path.join(OUT, 'dups.txt'), 'w') as f: f.write(repr(dups) + '\n')
print('P3B_W134 answers beyond the 38 targets (CTV j>0), certified with their reference: %d %s' % (len(EXTRA), EXTRA))
print('P3B_W134 total=%d accepted_bit_exact=%d (targets 38 + extra %d)' % (len(rows), ok, len(EXTRA)))
sys.exit(0 if ok == len(rows) == 38 + len(EXTRA) else 1)

