#!/usr/bin/env python3
"""P2H: what the declaration checks cost, per call, on the answer path and in the background (medians over many calls).
usage: p2h_overhead.py OUT_DIR TCC IMG REGISTRY PREFIXDIR PROGRAM...   (run under flock /tmp/cettapack-bench.lock)
  PREFIXDIR: a directory with each program's lazy files acc_NAME.* (a router run's image examples/); capture outputs are read
  from $CAPDIR/NAME.capture.out (default PREFIXDIR/o).
Measured, alternating with/without in every repetition (so drift hits both arms):
  L  the warm key lookup the router makes on every request of a routed file (t_cc cc --replay F), as a process call:
     without --decl vs with --decl --require ordered-stream --use closed (the HIT path: + manifest summary read, decl.json
     sha, coverage check); and the check's own time inside t_cc (p2h_us);
  B  the cold key build on a MISS (t_cc cc into an empty cache: signature + C export + [declaration derivation, decl.json,
     manifest block, check]);
  M  mk_replay.py on the cold path without and with P2H_DECL (import of p2h_decl + decl.json read + contract branches);
  V  the background verification (p2h_decl.py verify: independent re-derivation from kb.dag/kb.map) per entry.
Prints a table; writes OUT_DIR/overhead.tsv (every sample) and overhead.md."""
import sys, os, subprocess, time, statistics, shutil, json, re, tempfile
OUT, TCC, IMG, REG, PD = sys.argv[1:6]; PROGS = sys.argv[6:]
os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__)); SC1 = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(SC1))
deny = os.path.join(OUT, 'deny.txt')
open(deny, 'w').write(open(os.path.join(ROOT, 'bench/s2/inproc/search_dep.txt')).read() + open(os.path.join(ROOT, 'bench/s2/inproc/search_dep_s2.txt')).read())
K = ['--kernel', IMG + '/cetta', '--chainer', IMG, '--tvlib', IMG + '/tv_formulas.metta', '--deny', deny]
D = ['--decl', REG, '--require', 'ordered-stream', '--use', 'closed']
REPS = int(os.environ.get('REPS', '40')); BREPS = int(os.environ.get('BREPS', '8'))
def run(cmd, env=None):
    t = time.perf_counter_ns(); r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env); return (time.perf_counter_ns() - t) / 1e3, r
rows = []
def med(xs): return statistics.median(xs) if xs else float('nan')
for p in PROGS:
    name = os.path.basename(p)[:-6]; pre = os.path.join(PD, 'acc_' + name)
    rep = pre + '.replay.metta'
    if not os.path.exists(rep): print('skip (no replay)', name); continue
    c0 = os.path.join(OUT, 'c0'); c1 = os.path.join(OUT, 'c1'); memo = os.path.join(OUT, 'memo')
    # warm entries (built once; then HIT path)
    for c, x in ((c0, []), (c1, D)):
        run([TCC, 'cc', p, c] + K + x + ['--memo', memo]); run([TCC, 'put', p, c] + K + x + ['--replay', rep, '--memo', memo])   # replay.sha: the HIT path
    nq = len(re.findall(r'\(query\s', open(p).read()))   # query forms in the program (the per-query share divides by these)
    for i in range(REPS):
        for arm in ((0, 1) if i % 2 == 0 else (1, 0)):
            us, r = run([TCC, 'cc', p, c1 if arm else c0] + K + (D if arm else []) + ['--replay', rep, '--memo', memo])
            pu = re.search(r'p2h_us=([0-9.]+)', r.stdout)
            rows.append(('L', name, arm, us, float(pu.group(1)) if pu else '', r.stdout.split(' ')[0]))
    # cold builds
    for i in range(BREPS):
        for arm in ((0, 1) if i % 2 == 0 else (1, 0)):
            c = os.path.join(OUT, 'cb%d' % arm); shutil.rmtree(c, ignore_errors=True)
            us, r = run([TCC, 'cc', p, c] + K + (D if arm else []) + ['--memo', memo])
            ex = re.search(r'export_ms=([0-9.]+)', r.stdout); rows.append(('B', name, arm, us, float(ex.group(1)) if ex else '', r.stdout.split(' ')[0]))
    # mk_replay
    cap = os.path.join(os.environ.get('CAPDIR', os.path.join(PD, 'o')), name + '.capture.out')
    if os.path.exists(cap) and os.path.exists(pre + '.replay.tmpl'):
        td = tempfile.mkdtemp(dir=OUT)
        for f in os.listdir(PD):
            if f.startswith('acc_' + name + '.'): shutil.copy(os.path.join(PD, f), td)
        tp = os.path.join(td, 'acc_' + name); ent = [d for d in os.listdir(c1) if os.path.exists(os.path.join(c1, d, 'decl.json'))]
        dj = os.path.join(c1, ent[0], 'decl.json') if len(ent) == 1 else None
        for i in range(BREPS):
            for arm in ((0, 1) if i % 2 == 0 else (1, 0)):
                env = dict(os.environ); env.pop('P2H_DECL', None)
                if arm and dj: env['P2H_DECL'] = dj
                us, r = run(['python3', os.path.join(SC1, 'lazy/mk_replay.py'), tp, cap, tp + '.capexp.out'], env=env)
                rows.append(('M', name, arm, us, '', r.returncode))
        shutil.rmtree(td, ignore_errors=True)
    # background verification
    for d in os.listdir(c1):
        e = os.path.join(c1, d)
        if os.path.exists(os.path.join(e, 'decl.json')):
            for i in range(BREPS):
                us, r = run(['python3', os.path.join(HERE, 'p2h_decl.py'), 'verify', e, REG, p[:-6] + '.decl'])
                rows.append(('V', name, 1, us, '', r.stdout.split(' ')[1] if r.stdout else 'ERR'))
    shutil.rmtree(c0, ignore_errors=True); shutil.rmtree(c1, ignore_errors=True)
    rows.append(('Q', name, 0, nq, '', ''))
with open(os.path.join(OUT, 'overhead.tsv'), 'w') as f:
    f.write('step\tprogram\tp2h\tus\tinner\tstatus\n')
    for r in rows: f.write('\t'.join(map(str, r)) + '\n')
def per_prog(step, arm, col=3):
    d = {}
    for r in rows:
        if r[0] == step and r[2] == arm and r[col] != '': d.setdefault(r[1], []).append(float(r[col]))
    return {k: med(v) for k, v in d.items()}
nq = {r[1]: r[3] for r in rows if r[0] == 'Q'}
L0, L1, LI = per_prog('L', 0), per_prog('L', 1), per_prog('L', 1, 4)
B0, B1 = per_prog('B', 0), per_prog('B', 1); M0, M1 = per_prog('M', 0), per_prog('M', 1); V1 = per_prog('V', 1)
progs = sorted(L0)
def diff(a, b): return [b[k] - a[k] for k in progs if k in a and k in b]
lines = []
lines.append('| step (where) | without checks, median us | with checks, median us | added, median us (per program medians; min..max) | added per query, median us |')
lines.append('|---|---|---|---|---|')
def row(lbl, a, b, perq=True):
    dd = diff(a, b); pq = [ (b[k] - a[k]) / max(1, nq.get(k, 1)) for k in progs if k in a and k in b ]
    lines.append('| %s | %.0f | %.0f | %.0f (%.0f..%.0f) | %s |' % (lbl, med(list(a.values())), med(list(b.values())), med(dd), min(dd), max(dd), ('%.0f' % med(pq)) if perq else '-'))
row('L warm key lookup, t_cc cc --replay (answer path, every request of a routed file)', L0, L1)
lines.append('| L inside t_cc: the load check alone (p2h_us: manifest summary + decl.json sha + coverage) | - | %.1f | %.1f (%.1f..%.1f) | %.2f |' % (med(list(LI.values())), med(list(LI.values())), min(LI.values()), max(LI.values()), med([LI[k] / max(1, nq.get(k, 1)) for k in LI])))
row('B cold key build on a MISS (signature + C export [+ declaration derivation and check]) (answer path, once per version)', B0, B1)
if M0: row('M mk_replay.py on the cold path [+ P2H_DECL: import, decl read, contract branches] (answer path, once per version)', M0, M1)
lines.append('| V background verification, p2h_decl.py verify (off the answer path, before put) | - | %.0f | %.0f (%.0f..%.0f) | - |' % (med(list(V1.values())), med(list(V1.values())), min(V1.values()), max(V1.values())))
hdr = '# P2H overhead: %d programs, warm lookups %d reps per arm, cold builds / mk_replay / verify %d reps; arms alternated; process calls timed wall-clock (perf_counter_ns)\n' % (len(progs), REPS, BREPS)
open(os.path.join(OUT, 'overhead.md'), 'w').write(hdr + '\n'.join(lines) + '\n')
print(hdr + '\n'.join(lines))
print('checks: lookups with checks all HIT: %s; background verify all OK: %s' % (not [r for r in rows if r[0] == 'L' and r[5] != 'HIT'], not [r for r in rows if r[0] == 'V' and r[5] != 'OK']))
