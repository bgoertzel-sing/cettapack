#!/usr/bin/env python3
"""p2c_kernel_ident.py EXPDIR T_ANS OUT.tsv STEM... : per suite query, the in-process kernel (t_ans: CeTTa's cettapack_pln.c)
against the python exporter + pln_kernel3 (EXPDIR/STEM.{dag,map,k3}, run_kern.sh output).
Reference answers: pln_kernel3's non-empty roots in order, TV as printed (%.17g), bound atom = the map's statement of the root
(HYP* -> the query statement, as cpln_answers' hyp_fill and proof_proto2 do). Compared byte for byte with
  load:   t_ans load STEM.dag STEM.map      (the live router's path: python export, in-process kernel)
  export: t_ans export PROGRAM STEM.map     (in-process C export + kernel), only with --export PROGDIR (PROGRAM = PROGDIR/<path>)
Columns: id(qi) mode SAME|DIFF|<status> detail. Prints totals; exit 0."""
import sys, os, subprocess, re
EXPD, TA, OUT = sys.argv[1:4]; rest = sys.argv[4:]; PROG = None
if rest and rest[0] == '--export': PROG = rest[1]; rest = rest[2:]
files = {}
if PROG:
    for l in open(os.path.join(os.path.dirname(os.path.abspath(OUT)), 'suite_files.txt')):
        f = l.strip(); b = os.path.basename(f)[:-6]; files[b[5:] if b.startswith('test_') else b] = f
def ref(stem):
    mp = os.path.join(EXPD, stem + '.map'); k3 = os.path.join(EXPD, stem + '.k3')
    if not (os.path.exists(mp) and os.path.exists(k3)): return None
    stm = {}; qs = {}
    for l in open(mp):
        m = re.match(r'^Q (\d+) (\S+) (.*?) exp ', l)
        if m: qs[int(m.group(1))] = m.group(3); continue
        p = l.split(' ', 1)
        if p[0].isdigit() and ' = ' in l: stm[int(p[0])] = l.rstrip('\n').rsplit(' = ', 1)[1]
    R = {q: [] for q in qs}
    for l in open(k3):
        t = l.split()
        if not t or t[0] != 'Q': continue
        q = int(t[1])
        if len(t) >= 5 and t[2] != 'none' and t[3] != 'empty':
            a = stm.get(int(t[2]), '?')
            R.setdefault(q, []).append(('%s %s %s' % (t[3], t[4], a), '%s %s %s' % (t[3], t[4], qs[q]) if 'HYP*' in a else None))
    return R
def got(args):
    r = subprocess.run([TA] + args, capture_output=True, text=True, timeout=120); G = {}; L = None
    for l in r.stdout.split('\n'):
        t = l.split(' ', 4)
        if t[0] == 'LOAD': L = int(t[1])
        elif t[0] == 'Q': G[int(t[1])] = [int(t[2])]
        elif t[0] == 'A': G[int(t[1])].append('%s %s %s' % (t[3], t[4].split(' ', 1)[0], t[4].split(' ', 1)[1]))
    return L, G
rows = []; tot = {}
for stem in rest:
    R = ref(stem)
    if R is None: rows.append((stem, '-', 'NOREF', 'no python export/kernel output')); continue
    modes = [('load', [ 'load', os.path.join(EXPD, stem + '.dag'), os.path.join(EXPD, stem + '.map')])]
    if PROG and stem in files: modes.append(('export', ['export', os.path.join(PROG, files[stem]), os.path.join(EXPD, stem + '.map')]))
    for md, a in modes:
        L, G = got(a)
        for q in sorted(R):
            want = R[q]; g = G.get(q)
            if g is None: st = 'MISSING'; d = ''
            else:
                n = g[0]; ans = g[1:]
                exp_n = len(want) if want else -1   # cpln_answers: -1 = not in table; a query with roots but all empty -> 0
                # an answer whose map statement has HYP* (shape/implication contexts): the kernel's hyp_fill gives either the
                # raw statement or the query statement; either matches
                ok = len(want) == len(ans) and all(x == w[0] or (w[1] is not None and x == w[1]) for x, w in zip(ans, want))
                if ok and (n == len(want) or (not want and n <= 0)): st = 'SAME'; d = 'n=%d' % n
                else: st = 'DIFF'; d = 'want=%r got n=%d %r' % ([w[0] for w in want[:3]], n, ans[:3])
            rows.append(('%s(q%d)' % (stem, q), md, st, d)); tot[(md, st)] = tot.get((md, st), 0) + 1
with open(OUT, 'w') as f:
    for r in rows: f.write('\t'.join(map(str, r)) + '\n')
print(' '.join('%s:%s=%d' % (k[0], k[1], v) for k, v in sorted(tot.items())))
