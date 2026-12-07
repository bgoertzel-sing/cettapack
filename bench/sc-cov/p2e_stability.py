#!/usr/bin/env python3
"""p2e_stability.py LOG1 LOG2 LOG3 ... : order item 2 / acceptance 2. Route decisions of the P2E router across independent
repeats (each a fresh cache, cold path, probation and RUNS rounds), and the routed files' round medians.
Per file and repeat: the router's FINAL state, the number of paired samples it decided from, and the rounds' median
chainer ms B / median (replay + key) ms E (served arms). Ablations on the same samples, to show where stability comes from:
  p2d rule   : the first probe pair alone, P2D's rule (replay + key < min(capture, plain)) -> route
  med3       : median ratio of the first 3 probe pairs >= 1.00 -> route (more samples, no hysteresis band)
  p2e        : the router's decision (sequential, median - 2 se >= 1.00 to enter, median < 1.00 to leave)
A file only counts for an ablation if it reached probation in that repeat (verified, native answer, not chainer-only)."""
import sys, re, statistics as st
logs = sys.argv[1:]
R = []
for p in logs:
    D = {'final': {}, 'probe': {}, 'cap': {}, 'runs': {}, 'cd': {}, 'keep': {}}
    for l in open(p):
        t = l.split()
        if l.startswith('FINAL '): D['final'][t[1]] = t[2].split('=')[1]
        elif l.startswith('COLD '): D['cap'][t[1]] = int(re.search(r'capture_ms=(\d+)', l).group(1))
        elif l.startswith('PROBE '):
            m = re.search(r'plain_ms=(\d+) replay_ms=(\d+) key_ms=(\d+)', l); D['probe'].setdefault(t[1], []).append(tuple(int(x) for x in m.groups()))
        elif l.startswith('COSTDEC '): D['cd'][t[1]] = l.split(None, 3)[3].strip()
        elif l.startswith('KEEP '): D['keep'].setdefault(t[1], l.split(None, 2)[2].strip())
        else:
            m = re.match(r'^(\S+) (plain|replay) r(\d+) rc=\d+ ms=(\d+) sig_ms=(\d+)', l)
            if m: D['runs'].setdefault((m.group(1), m.group(2)), []).append(int(m.group(4)) + (int(m.group(5)) if m.group(2) == 'replay' else 0))
    R.append(D)
names = sorted(set().union(*[set(D['final']) for D in R]))
def p2d_rule(D, n):
    pr = D['probe'].get(n)
    if not pr: return None
    p, r, k = pr[0]; return 'routed' if r + k < min(D['cap'].get(n, 10 ** 9), p) else 'chainer'
def med3(D, n):
    pr = D['probe'].get(n)
    if not pr or len(pr) < 3: return None if not pr else ('routed' if st.median([p / max(r + k, 1) for p, r, k in pr]) >= 1.0 else 'chainer')
    return 'routed' if st.median([p / max(r + k, 1) for p, r, k in pr[:3]]) >= 1.0 else 'chainer'
print('| file | ' + ' | '.join('repeat %d: state (samples), B/E' % (i + 1) for i in range(len(R))) + ' | same? | p2d rule per repeat | med3 per repeat |')
print('|---|' + '---|' * len(R) + '---|---|---|')
flip = {'p2e': [], 'p2d': [], 'med3': []}; low = []
for n in names:
    cells = []; fs = []; a1 = []; a2 = []
    for D in R:
        fin = D['final'].get(n, '?'); fs.append(fin); np_ = len(D['probe'].get(n, []))
        B = D['runs'].get((n, 'plain')); E = D['runs'].get((n, 'replay'))
        x = st.median(B) / st.median(E) if B and E else float('nan')
        if fin == 'routed' and x == x and x < 1.0: low.append((n, x))
        cells.append('%s (%d), %.2fx' % (fin, np_, x) if fin == 'routed' else '%s (%d)%s' % (fin, np_, '' if np_ else ': ' + D['keep'].get(n, '')[:50]))
        a1.append(p2d_rule(D, n)); a2.append(med3(D, n))
    same = len(set(fs)) == 1
    if not same: flip['p2e'].append(n)
    if None not in a1 and len(set(a1)) > 1: flip['p2d'].append(n)
    if None not in a2 and len(set(a2)) > 1: flip['med3'].append(n)
    print('| %s | %s | %s | %s | %s |' % (n[4:] if n.startswith('e2e_') else n, ' | '.join(cells), 'yes' if same else '**NO**', ' '.join(x or '-' for x in a1), ' '.join(x or '-' for x in a2)))
print()
print('Files: %d. Decision differs across repeats: P2E %d %s; P2D single-sample rule %d %s; median of 3 without hysteresis %d %s'
      % (len(names), len(flip['p2e']), ' '.join(flip['p2e']), len(flip['p2d']), ' '.join(flip['p2d']), len(flip['med3']), ' '.join(flip['med3'])))
print('Routed files under 1.00x by their round medians: %d %s' % (len(low), ' '.join('%s=%.2f' % x for x in low)))
