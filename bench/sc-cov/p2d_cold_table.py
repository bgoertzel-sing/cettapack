#!/usr/bin/env python3
"""p2d_cold_table.py P2C_ACCEPT_LOG P2D_LOG : cold time on the suite files, P2C against P2D, per step and summed (ms).
P2C steps (accept.sh COLD lines): python export via sigcache on a miss (sig_miss_ms), C key check on a miss (csig_miss_ms),
C export inside CeTTa (cexport_run_ms - empty_run_ms), proof_proto2, gen_lazy, capture run, mk_replay. P2C's router also
ran the plain program for the miss's own output: its round-1 plain time is shown as a separate row.
P2D steps (accept_p2d.sh COLD lines): key + in-process C export (key_miss_ms), proof_proto2, gen_lazy, capture run, mk_replay,
cold gate, t_cc put; the plain program runs concurrently (plain_cold_ms, overlapped) and cold_wall_ms is the measured wall
time from the key miss to the printed output. Also prints item 1's gate per file (COLDGATE line, and the round-1 check of
the printed output against a real plain run)."""
import sys, re
def cold(path):
    d = {}; g = {}; c1 = {}; pl = {}
    for l in open(path):
        if l.startswith('COLD '):
            t = l.split(); d[t[1]] = {k: v for k, v in (x.split('=', 1) for x in t[2:])}
        elif l.startswith('COLDGATE '): g[l.split()[1]] = l.split(None, 2)[2].strip()
        elif l.startswith('GATE ') and ' r1 ' in l:
            m = re.search(r'cold_printed_vs_plain=(\S+)', l); c1[l.split()[1]] = m.group(1) if m else '-'
        else:
            m = re.match(r'^(\S+) plain r1 rc=\d+ ms=(\d+)', l)
            if m: pl[m.group(1)] = int(m.group(2))
    return d, g, c1, pl
A, _, _, Apl = cold(sys.argv[1]); B, G, C1, Bpl = cold(sys.argv[2])
names = [n for n in B if n in A]
f = lambda x: float(x) if x not in ('-', '') else 0.0
S = {}
def add(k, v): S[k] = S.get(k, 0) + v
for n in names:
    a = A[n]; b = B[n]
    add('p2c python export (sigcache miss)', f(a['sig_miss_ms'])); add('p2c C key check (miss)', f(a['csig_miss_ms']))
    add('p2c C export in CeTTa', max(0, f(a['cexport_run_ms']) - f(a['empty_run_ms']))); add('p2c proof_proto2', f(a['proofs_ms']))
    add('p2c gen_lazy', f(a['gen_ms'])); add('p2c capture run', f(a['capture_ms'])); add('p2c mk_replay', f(a['mkreplay_ms']))
    add('p2c plain run for the output', Apl.get(n, 0))
    add('p2d key + C export (miss)', f(b['key_miss_ms'])); add('p2d proof_proto2', f(b['proofs_ms'])); add('p2d gen_lazy', f(b['gen_ms']))
    add('p2d capture run', f(b['capture_ms'])); add('p2d mk_replay', f(b['mkreplay_ms'])); add('p2d cold gate', f(b['gate_ms'])); add('p2d t_cc put', f(b['put_ms']))
    add('p2d plain run (concurrent)', f(b['plain_cold_ms'])); add('p2d cold wall', f(b['cold_wall_ms']))
rows = [('key/export on a miss', S['p2c python export (sigcache miss)'] + S['p2c C key check (miss)'] + S['p2c C export in CeTTa'], S['p2d key + C export (miss)']),
        ('  of which python export via sigcache', S['p2c python export (sigcache miss)'], 0),
        ('  of which C key check', S['p2c C key check (miss)'], None), ('  of which C export inside CeTTa', S['p2c C export in CeTTa'], None),
        ('proof_proto2', S['p2c proof_proto2'], S['p2d proof_proto2']), ('gen_lazy', S['p2c gen_lazy'], S['p2d gen_lazy']),
        ('capture run', S['p2c capture run'], S['p2d capture run']), ('mk_replay', S['p2c mk_replay'], S['p2d mk_replay']),
        ('cold gate', 0, S['p2d cold gate']), ('t_cc put', None, S['p2d t_cc put'])]
p2c_sum = sum(x[1] or 0 for x in rows if not x[0].startswith('  ')); p2d_sum = sum(x[2] or 0 for x in rows if not x[0].startswith('  '))
print('Cold time on %d suite files (ms, summed over files)\n' % len(names))
print('| step | P2C | P2D |\n|---|---|---|')
for k, a, b in rows: print('| %s | %s | %s |' % (k, '-' if a is None else '%.0f' % a, '-' if b is None else '%.0f' % b))
print('| sum of steps (P2C: the cold ledger as P2C reported it) | %.0f | %.0f |' % (p2c_sum, p2d_sum))
print('| plain run for the miss\'s own output | %.0f (sequential, P2C round-1 plain) | %.0f (concurrent with the steps above) |' % (S['p2c plain run for the output'], S['p2d plain run (concurrent)']))
print('| wall time of the first (cold) run: P2C = plain run + cold steps; P2D = measured | %.0f | %.0f |' % (p2c_sum + S['p2c plain run for the output'], S['p2d cold wall']))
print('| chainer CPU runs on a miss | 2 (plain + capture) | 2 concurrent (P2D_COLD_VERIFY=par) or 1 (struct) |')
print('\nItem 1 gate per file (COLDGATE: structural check, expanded capture vs the concurrent plain run, what was printed; r1: printed output vs the round-1 plain run)\n')
print('| file | cold gate | printed output vs round-1 plain |\n|---|---|---|')
for n in B: print('| %s | %s | %s |' % (n[4:] if n.startswith('e2e_') else n, G.get(n, '?'), C1.get(n, '?')))
