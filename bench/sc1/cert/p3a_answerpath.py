#!/usr/bin/env python3
"""p3a_answerpath.py -- is the answer path unchanged by P3A? (P3A acceptance 3, the answer-path table)
usage: p3a_answerpath.py OUTDIR REPS NWARM NAME...     env: IMG, TCC, FE_CHECK, P3A_TCERT (as for accept_p2f.sh)
For each program and repetition, both arms alternate (order flipped every repetition): P3A_CERT=1 and P3A_CERT=0, each
a fresh cold path through the router (accept_p2f.sh, P2F_EDIT=1, P2H on, P2E_COLD_ONLY=1: key MISS, export, proofs,
gen_lazy, capture, mk_replay, the printed answer; the background verification, and with P3A the certificate emit and
replay, then put). Recorded: cold_wall_ms (the answer is printed: the answer path), verify_done_ms (background job done:
from then on a HIT is possible), fg/bg CPU. Then NWARM warm key lookups (t_cc cc --replay, the request path of a routed
file; HIT) on that arm's cache, each timed as a process call. Writes OUTDIR/answerpath.tsv and prints a markdown table of
per-program medians per arm and the median over programs."""
import sys, os, re, subprocess, time, statistics
OUT, REPS, NWARM = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); NAMES = sys.argv[4:]
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
IMG = os.environ['IMG']; TCC = os.environ['TCC']; X = os.path.join(IMG, 'examples')
REG = os.path.join(ROOT, 'bench/sc1/contracts/registry.txt')
os.makedirs(OUT, exist_ok=True)
rows = []
def field(line, k):
    m = re.search(r' %s=([^ ]+)' % k, line); return m.group(1) if m else '-'
for rep in range(REPS):
    for n in NAMES:
        arms = ['1', '0'] if (rep + NAMES.index(n)) % 2 == 0 else ['0', '1']
        for arm in arms:
            o = os.path.join(OUT, 'r%d_%s_p3a%s' % (rep, n, arm))
            subprocess.run(['rm', '-rf', o])
            env = dict(os.environ, P2F_EDIT='1', P3A_CERT=arm, P2E_COLD_ONLY='1', RUNS='1', P2D_MEMO=os.path.join(o, 'idmemo'))
            with open(o + '.out', 'w') as f: subprocess.run(['sh', os.path.join(ROOT, 'bench/sc1/accept/accept_p2f.sh'), o, n], env=env, stdout=f, stderr=subprocess.STDOUT)
            log = open(os.path.join(o, 'log.txt')).read().split('\n')
            cold = next((l for l in log if l.startswith('COLD %s ' % n)), '')
            deny = os.path.join(o, 'deny.txt'); cc = os.path.join(o, 'ccache')
            cmd = [TCC, 'cc', os.path.join(X, n + '.metta'), cc, '--kernel', os.path.join(IMG, 'cetta'), '--chainer', IMG, '--tvlib', os.path.join(IMG, 'tv_formulas.metta'),
                   '--deny', deny, '--memo', os.path.join(o, 'idmemo'), '--decl', REG, '--require', 'ordered-stream', '--use', 'closed', '--replay', os.path.join(X, 'acc_%s.replay.metta' % n)]
            us = []; st = set()
            for _ in range(NWARM):
                t0 = time.perf_counter(); p = subprocess.run(cmd, capture_output=True, text=True); us.append((time.perf_counter() - t0) * 1e6); st.add(p.stdout.split(' ')[0])
            hascert = os.path.exists(os.path.join(o, 'o', n + '.cert.json'))
            rows.append(dict(rep=rep, name=n, arm=arm, cold=field(cold, 'cold_wall_ms'), vdone=field(cold, 'verify_done_ms'), fg=field(cold, 'fg_cpu_ms'), bg=field(cold, 'bg_cpu_ms'),
                             p3a=field(cold, 'p3a_cert'), emit=field(cold, 'p3a_emit_ms'), replay=field(cold, 'p3a_replay_ms'), state=field(cold, 'verify_state'),
                             warm_us=statistics.median(us), warm_status='/'.join(sorted(st)), cert=hascert))
            print('ROW', rows[-1], flush=True)
with open(os.path.join(OUT, 'answerpath.tsv'), 'w') as f:
    ks = list(rows[0].keys()); f.write('\t'.join(ks) + '\n')
    for r in rows: f.write('\t'.join(str(r[k]) for k in ks) + '\n')
def med(xs):
    xs = [float(x) for x in xs if x not in ('-', '', None)]; return statistics.median(xs) if xs else float('nan')
print('| program | arm | cold_wall_ms (answer path) | warm lookup us (answer path) | verify_done_ms (background) | emit ms | replay ms | warm status | cert written |')
print('|---|---|---|---|---|---|---|---|---|')
summ = {'1': [[], [], []], '0': [[], [], []]}
for n in NAMES:
    for arm in ('0', '1'):
        rs = [r for r in rows if r['name'] == n and r['arm'] == arm]
        c, w, v = med(r['cold'] for r in rs), med(r['warm_us'] for r in rs), med(r['vdone'] for r in rs)
        summ[arm][0].append(c); summ[arm][1].append(w); summ[arm][2].append(v)
        print('| %s | P3A_CERT=%s | %.0f | %.0f | %.0f | %s | %s | %s | %s |' % (n, arm, c, w, v, '/'.join(r['emit'] for r in rs), '/'.join(r['replay'] for r in rs),
              ','.join(sorted(set(r['warm_status'] for r in rs))), ','.join(sorted(set(str(r['cert']) for r in rs)))))
print()
for arm in ('0', '1'):
    print('MEDIAN_OVER_PROGRAMS P3A_CERT=%s cold_wall_ms=%.0f warm_lookup_us=%.0f verify_done_ms=%.0f' % (arm, statistics.median(summ[arm][0]), statistics.median(summ[arm][1]), statistics.median(summ[arm][2])))
d = [a - b for a, b in zip(summ['1'][0], summ['0'][0])]; e = [a - b for a, b in zip(summ['1'][1], summ['0'][1])]
print('PAIRED_DIFF (P3A on - off) cold_wall_ms median=%.0f min=%.0f max=%.0f ; warm_lookup_us median=%.0f min=%.0f max=%.0f' % (statistics.median(d), min(d), max(d), statistics.median(e), min(e), max(e)))
