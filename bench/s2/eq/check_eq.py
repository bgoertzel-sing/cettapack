#!/usr/bin/env python3
"""check_eq.py OUTDIR [RUNS]: S2 answer check on run_eq.sh output (OUTDIR/{chainer,inproc}/rN/<ex>.*).
Per round and example: inproc stdout must equal the chainer stdout line by line (IEEE-exact, since lines carry repr'd
doubles). A differing line is accepted only if its example is in KNOWN_DIFFS (search-dependent base rates traced in
bench/s2/trace/STEP2_SUMMARY.md); then both values are printed. Routing: lines of inproc stderr matching ROUTE_RE
(env, default r'^\(pln-route (kernel|chainer)') are counted per example; a round with 0 routing lines is refused
(the patched primitive was not active). Exit 1 on any unexplained diff, missing file, nonzero exit or no routing."""
import sys, os, re, collections
OUT = sys.argv[1]; RUNS = int(sys.argv[2]) if len(sys.argv) > 2 else 3
ROUTE = re.compile(os.environ.get('ROUTE_RE', r'^\(pln-route (kernel|chainer)'))
KNOWN_DIFFS = {'flyingraven': 'Sam: merge of an early Not snapshot (SAM_flyingraven.md)',
               's0_w2_wmtm': 'Q1/Q4: c_soil/c_promoted folds unrefined within budget 100 (W2_trace.md)'}
TRACE = re.compile(r'^\((cpu-fire|cpu-out|fold-fire|fold-commit) ')
def lines(p): return [l for l in open(p, errors='replace').read().split('\n') if not TRACE.match(l)]
bad = []; routes_tot = collections.Counter()
for r in range(1, RUNS + 1):
    C = os.path.join(OUT, 'chainer', 'r%d' % r); I = os.path.join(OUT, 'inproc', 'r%d' % r)
    if not (os.path.isdir(C) and os.path.isdir(I)): print('r%d MISSING arm dir' % r); bad.append('r%d' % r); continue
    rr = 0
    for f in sorted(x for x in os.listdir(C) if x.endswith('.stdout')):
        ex = f[:-7]; ci = os.path.join(I, f)
        if not os.path.exists(ci): print('r%d %-40s MISSING inproc' % (r, ex)); bad.append(ex); continue
        ex_c = open(os.path.join(C, ex + '.exit')).read().strip(); ex_i = open(os.path.join(I, ex + '.exit')).read().strip()
        a, b = lines(os.path.join(C, f)), lines(ci)
        diffs = [(k, x, y) for k, (x, y) in enumerate(zip(a, b)) if x != y]
        if len(a) != len(b): diffs.append((min(len(a), len(b)), 'len %d' % len(a), 'len %d' % len(b)))
        rt = collections.Counter(m.group(1) for m in (ROUTE.match(l) for l in open(os.path.join(I, ex + '.stderr'), errors='replace')) if m)
        rr += sum(rt.values()); routes_tot.update(rt)
        st = 'SAME' if not diffs else ('KNOWN-DIFF' if ex in KNOWN_DIFFS else 'DIFF')
        print('r%d %-40s %-10s exit %s/%s route kernel=%d chainer=%d%s' % (r, ex, st, ex_c, ex_i, rt['kernel'], rt['chainer'],
              '  [%s]' % KNOWN_DIFFS[ex] if st == 'KNOWN-DIFF' else ''))
        for k, x, y in diffs[:6]:
            sa = re.findall(r'STV [-0-9.e]+ [-0-9.e]+', x); sb = re.findall(r'STV [-0-9.e]+ [-0-9.e]+', y)
            dd = [(u, v) for u, v in zip(sa, sb) if u != v]
            u, v = dd[0] if dd else ((sa[-1] if sa else x[:60]), (sb[-1] if sb else y[:60]))
            print('     line %d chainer %s | inproc %s' % (k + 1, u, v))
        if st == 'DIFF' or ex_c != '0' or ex_i != '0': bad.append('r%d:%s' % (r, ex))
    if rr == 0: print('r%d NO ROUTING LINES (primitive inactive?)' % r); bad.append('r%d:no-routing' % r)
print('routing total kernel=%d chainer=%d; FAIL: %s' % (routes_tot['kernel'], routes_tot['chainer'], ','.join(bad) if bad else 'none'))
sys.exit(1 if bad else 0)
