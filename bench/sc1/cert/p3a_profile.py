#!/usr/bin/env python3
"""p3a_profile.py -- where does the certificate check spend its time? (P3A order item 5: name the slowest step)
usage: p3a_profile.py OUT.tsv REPS LIST      LIST lines: NAME<TAB>EMIT ARGS<TAB>REPLAY ARGS (as p3a_emit.py / p3a_replay.py take them;
the emit args' --out is the certificate the replay args read). For each entry and repetition: the wall time of an empty
Python start (python3 -c pass), of the emitter and of the replayer as processes, and their phases (P3A_PROFILE=1):
emit: t_cert (the kernel witness), build (parse, side conditions, records and their self hashes), write+hash;
replay: load (read and parse the JSON), selfhash, sig_deps (signature, dependency and residual hashes), rules_scope,
dag_order (DAG binding and order rules), recompute (side conditions and values). Prints medians per entry and the share of
each step in the total."""
import sys, os, subprocess, time, statistics, re
OUT, REPS, LST = sys.argv[1], int(sys.argv[2]), sys.argv[3]
HERE = os.path.dirname(os.path.abspath(__file__))
rows = []
def run(cmd):
    env = dict(os.environ, P3A_PROFILE='1'); t0 = time.perf_counter(); p = subprocess.run(cmd, capture_output=True, text=True, env=env)
    return (time.perf_counter() - t0) * 1000, p.stdout, p.stderr
for line in open(LST):
    t = line.rstrip('\n').split('\t')
    if len(t) < 3: continue
    name, ea, ra = t[0], t[1].split(), t[2].split()
    for rep in range(REPS):
        base, _, _ = run([sys.executable, '-c', 'pass'])
        ew, eo, ee = run([sys.executable, os.path.join(HERE, 'p3a_emit.py')] + ea)
        rw, ro, re_ = run([sys.executable, os.path.join(HERE, 'p3a_replay.py')] + ra)
        d = dict(name=name, rep=rep, python_start_ms=base, emit_wall_ms=ew, replay_wall_ms=rw, verdict=ro.split()[1] if ro.split() else '-')
        for src in (ee, re_):
            for k, v in re.findall(r'(\w+)_ms=([0-9.]+)', ' '.join(l for l in src.split('\n') if l.startswith('P3A_PROFILE'))):
                d[('emit_' if src is ee else 'replay_') + k + '_ms'] = float(v)
        m = re.search(r'nodes=(\d+)', ro); d['nodes'] = int(m.group(1)) if m else 0
        rows.append(d)
keys = sorted(set(k for r in rows for k in r if k not in ('name', 'rep', 'verdict')))
with open(OUT, 'w') as f:
    f.write('name\trep\tverdict\t' + '\t'.join(keys) + '\n')
    for r in rows: f.write('%s\t%d\t%s\t' % (r['name'], r['rep'], r['verdict']) + '\t'.join('%.2f' % r.get(k, float('nan')) for k in keys) + '\n')
names = []
for r in rows:
    if r['name'] not in names: names.append(r['name'])
steps = ['python_start_ms', 'emit_tcert_ms', 'emit_build_ms', 'emit_write_hash_ms', 'replay_load_ms', 'replay_selfhash_ms', 'replay_sig_deps_ms', 'replay_rules_scope_ms', 'replay_dag_order_ms', 'replay_recompute_ms']
print('| entry | nodes | emit wall | replay wall | python start | ' + ' | '.join(s.replace('_ms', '') for s in steps[1:]) + ' |')
print('|---|---|---|---|---|' + '---|' * (len(steps) - 1))
tot = dict((s, 0.0) for s in steps); tot['emit_wall_ms'] = tot['replay_wall_ms'] = 0.0
for n in names:
    rs = [r for r in rows if r['name'] == n]; md = lambda k: statistics.median([r.get(k, 0.0) for r in rs])
    for k in tot: tot[k] += md(k)
    print('| %s | %d | %.1f | %.1f | %.1f | ' % (n, rs[0]['nodes'], md('emit_wall_ms'), md('replay_wall_ms'), md('python_start_ms')) + ' | '.join('%.2f' % md(s) for s in steps[1:]) + ' |')
wall = tot['emit_wall_ms'] + tot['replay_wall_ms']
start = 2 * tot['python_start_ms']
print()
print('TOTAL over %d entries (sums of medians, ms): emit+replay wall %.1f; two interpreter starts %.1f (%.0f%%); ' % (len(names), wall, start, 100 * start / wall) +
      '; '.join('%s %.1f (%.0f%%)' % (s.replace('_ms', ''), tot[s], 100 * tot[s] / wall) for s in steps[1:]))
