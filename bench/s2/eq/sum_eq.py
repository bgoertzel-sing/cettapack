#!/usr/bin/env python3
"""sum_eq.py OUTDIR [RUNS]: paired timing summary of run_eq.sh output.
Per example: median wall seconds (GNU time %e) of chainer and inproc over RUNS rounds, and ratio chainer/inproc.
Suite: sum of per-example medians per arm; inproc build seconds (env.txt inproc_build_time, first field) are added
to the inproc suite total for the 'build included' ratio. Refuses (exit 1) on a missing/unparsable time or nonzero exit."""
import sys, os, statistics
OUT = sys.argv[1]; RUNS = int(sys.argv[2]) if len(sys.argv) > 2 else 3
def wall(arm, r, ex):
    d = os.path.join(OUT, arm, 'r%d' % r)
    if open(os.path.join(d, ex + '.exit')).read().strip() != '0': raise ValueError('exit')
    return float(open(os.path.join(d, ex + '.time')).read().strip().split('\n')[-1].split()[0])
build = 0.0
for l in open(os.path.join(OUT, 'env.txt')):
    if l.startswith('inproc_build_time='): build = float(l.split('=', 1)[1].split()[0])
exs = sorted(f[:-5] for f in os.listdir(os.path.join(OUT, 'chainer', 'r1')) if f.endswith('.time'))
bad = []; tc = ti = 0.0
print('%-40s %10s %10s %8s' % ('example', 'chainer_s', 'inproc_s', 'ratio'))
for ex in exs:
    try:
        c = statistics.median(wall('chainer', r, ex) for r in range(1, RUNS + 1))
        i = statistics.median(wall('inproc', r, ex) for r in range(1, RUNS + 1))
    except (OSError, ValueError, IndexError) as e:
        print('%-40s REFUSED (%s)' % (ex, e)); bad.append(ex); continue
    tc += c; ti += i
    print('%-40s %10.2f %10.2f %8.1fx' % (ex, c, i, c / i if i else float('inf')))
print('SUITE chainer %.2f s, inproc %.2f s (+ build %.2f s) -> %.1fx run-only, %.1fx build included; refused: %s' % (
    tc, ti, build, tc / ti if ti else 0, tc / (ti + build) if ti + build else 0, ','.join(bad) or 'none'))
sys.exit(1 if bad or not exs else 0)
