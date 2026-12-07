#!/usr/bin/env python3
"""p3b_checker_timing.py -- per-pack checker time before (a fresh Python process per emit and per replay, P3A) and after
(the long-lived processes of p3b_checkd.py), on the same packs, the same arguments, alternating, at nice 19 as in the
router (order item 3, acceptance 3).

usage: p3b_checker_timing.py LIST OUTDIR REPS
  LIST lines: NAME<TAB>EMIT_ARGS<TAB>REPLAY_ARGS   (EMIT_ARGS may be '-': replay only; arguments as for the command lines)
Before: nice -n 19 python3 p3a_emit.py EMIT_ARGS; nice -n 19 python3 p3a_replay.py REPLAY_ARGS (wall time each, as
subprocesses). After: one request each to the daemons (started here once, at nice 19, by p3b_checkd.sh start), sent by
the router's protocol (request file, a line on req.fifo, the answer read from a FIFO). The verdict lines of the two
paths must agree (apart from ms=); a disagreement is reported. Writes OUTDIR/timing.tsv and OUTDIR/table.md.
"""
import sys, os, subprocess, time, shlex, re, statistics

HERE = os.path.dirname(os.path.abspath(__file__))
LST, OUT, REPS = sys.argv[1], sys.argv[2], int(sys.argv[3])
os.makedirs(OUT, exist_ok=True)
CK = os.path.join(OUT, 'checkd')
print(subprocess.run(['sh', os.path.join(HERE, 'p3b_checkd.sh'), 'start', CK], capture_output=True, text=True).stdout.strip())


def norm(line):
    return re.sub(r' ms=[0-9.]+', '', line.strip())


def process(script, args):
    t0 = time.perf_counter()
    p = subprocess.run(['nice', '-n', '19', sys.executable, os.path.join(HERE, script)] + args, capture_output=True, text=True)
    ms = (time.perf_counter() - t0) * 1000.0
    lines = (p.stdout + p.stderr).strip().split('\n')
    return ms, lines[-1] if lines else ''


def daemon(mode, tag, args):
    d = os.path.join(CK, mode); rq = os.path.join(d, 'rq.t.' + tag); rp = os.path.join(d, 'rp.t.' + tag)
    t0 = time.perf_counter()
    if not os.path.exists(rp): os.mkfifo(rp)
    with open(rq, 'w') as f: f.write(''.join(a + '\n' for a in args))
    with open(os.path.join(d, 'req.fifo'), 'w') as f: f.write('%s %s\n' % (rq, rp))
    with open(rp) as f: line = f.readline()
    return (time.perf_counter() - t0) * 1000.0, line.strip()


rows = [l.rstrip('\n').split('\t') for l in open(LST) if l.strip()]
res = []; bad = []
for name, ea, ra in rows:
    E = None if ea == '-' else shlex.split(ea); R = shlex.split(ra)
    for rep in range(REPS):
        order = ('before', 'after') if rep % 2 == 0 else ('after', 'before')
        for arm in order:
            if arm == 'before':
                em, el = process('p3a_emit.py', E) if E else (0.0, '-')
                rm, rl = process('p3a_replay.py', R)
            else:
                em, el = daemon('emit', name, E) if E else (0.0, '-')
                rm, rl = daemon('replay', name, R)
            res.append((name, rep, arm, em, rm, el, rl))
    v = {arm: norm(rl) for (n, rep, arm, em, rm, el, rl) in res if n == name}
    if v.get('before') != v.get('after'): bad.append((name, v))
print(subprocess.run(['sh', os.path.join(HERE, 'p3b_checkd.sh'), 'stop', CK], capture_output=True, text=True).stdout.strip())
with open(os.path.join(OUT, 'timing.tsv'), 'w') as f:
    f.write('pack\trep\tarm\temit_ms\treplay_ms\temit_line\treplay_line\n')
    for r in res: f.write('%s\t%d\t%s\t%.2f\t%.2f\t%s\t%s\n' % r)
tab = ['| pack | emit before | emit after | replay before | replay after | emit+replay before | emit+replay after | after/before |',
       '|---|---|---|---|---|---|---|---|']
sb = sa = 0.0; ratios = []; per = []
for name, ea, ra in rows:
    med = {}
    for arm in ('before', 'after'):
        es = [r[3] for r in res if r[0] == name and r[2] == arm]; rs = [r[4] for r in res if r[0] == name and r[2] == arm]
        med[arm] = (statistics.median(es), statistics.median(rs))
    b, a = sum(med['before']), sum(med['after']); sb += b; sa += a; ratios.append(a / b); per.append((name, b, a))
    tab.append('| %s | %s | %s | %.1f | %.1f | %.1f | %.1f | %.2f |' % (name, '-' if ea == '-' else '%.1f' % med['before'][0], '-' if ea == '-' else '%.1f' % med['after'][0],
               med['before'][1], med['after'][1], b, a, a / b))
tab.append('| **all %d packs (sum of medians)** | | | | | **%.0f ms** | **%.0f ms** | **%.2f** |' % (len(rows), sb, sa, sa / sb))
open(os.path.join(OUT, 'table.md'), 'w').write('\n'.join(tab) + '\n')
print('\n'.join(tab))
print('P3B_TIMING packs=%d reps=%d before_sum_ms=%.1f after_sum_ms=%.1f ratio=%.3f median_ratio=%.3f verdict_disagreements=%d %s' % (
    len(rows), REPS, sb, sa, sa / sb, statistics.median(ratios), len(bad), bad[:3]))
sys.exit(1 if bad else 0)
