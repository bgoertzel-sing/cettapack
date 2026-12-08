#!/usr/bin/env python3
"""p4c_seeds.py (P4C): seeded bad certificates for p4c_replay.py, made from real certificates of the scale test.
usage: p4c_seeds.py EPS_CERT FORCE_CERT OUTDIR   -> OUTDIR/<seed>.cert and OUTDIR/expected.tsv (seed, expected reason)
Each seed changes one answer (the first, or the first with a box/pruned node) and keeps the rest."""
import sys, os
eps, force, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
def blocks(path):
    hdr = None; ans = []
    for l in open(path):
        if l.startswith('P4C'): hdr = l; continue
        if l.startswith('A '): ans.append([l])
        else: ans[-1].append(l)
    return hdr, ans
def write(name, hdr, ans, reason, exp):
    with open(os.path.join(out, name + '.cert'), 'w') as f:
        f.write(hdr); [f.writelines(a) for a in ans]
    exp.append((name, reason))
def hx(x): return float.hex(x)
def up(x): import math; return math.nextafter(x, 2.0)
exp = []
H, A = blocks(eps)
def mod(ans, i, fn):
    a = [list(b) for b in ans]; a[0][i] = fn(a[0][i]); return a
# eps certificate (nothing pruned)
t = A[0][0].split(); a = [list(b) for b in A]; t[5] = '3'; t[6] = hx(0.125); a[0][0] = ' '.join(t) + '\n'; write('k_claimed_no_prune', H, a, 'PRUNE_RULE', exp)
xi = next(i for i, l in enumerate(A[0]) if l.startswith('N ') and l.split()[2] == 'M')
def bump(l):
    t = l.split(); v = float.fromhex(t[5]); w = up(v); t[5] = hx(w); t[6] = hx(w); return ' '.join(t) + '\n'
write('exact_value_1ulp', H, mod(A, xi, bump), 'EXACT_MISMATCH', exp)
def rootmod(l):
    t = l.split(); t[4] = hx(up(float.fromhex(t[4]))); return ' '.join(t) + '\n'
write('root_interval_changed', H, mod(A, 1, rootmod), 'ROOT_MISMATCH', exp)
def massmod(l):
    t = l.split(); t[7] = hx(2e-3); t[8] = hx(2e-3); return ' '.join(t) + '\n'
write('mass_over_budget', H, mod(A, 0, massmod), 'MASS_OVER_BUDGET', exp)
def esmod(l):
    t = l.split(); t[8] = hx(2e-3); return ' '.join(t) + '\n'
write('E_s_over_eps', H, mod(A, 0, esmod), 'EPS_EXCEEDED', exp)
a = [list(b) for b in A]; del a[0][3]; write('node_record_dropped', H, a, 'PRUNE_RULE', exp)
# forced-pruning certificate (pruned answers)
H2, B = blocks(force)
bi = next(i for i, l in enumerate(B[0]) if l.startswith('N ') and l.split()[3] == 'B' and l.split()[2] == 'M')
def narrow(l):
    t = l.split(); t[7] = hx(up(float.fromhex(t[7]))); return ' '.join(t) + '\n'
write('box_conf_lower_raised_1ulp', H2, mod(B, bi, narrow), 'IV_NOT_CONTAINED', exp)
def mass_under(l):
    t = l.split(); t[7] = hx(float.fromhex(t[7]) - 1.0); return ' '.join(t) + '\n'
write('mass_understated', H2, mod(B, 0, mass_under), 'MASS_UNDERSTATED', exp)
pi = next(i for i, l in enumerate(B[0]) if l.startswith('N ') and l.split()[3] == 'P')
def iota_under(l):
    t = l.split(); t[4] = hx(0.5); return ' '.join(t) + '\n'
write('influence_understated', H2, mod(B, pi, iota_under), 'MASS_UNDERSTATED', exp)
def es_under(l):
    t = l.split(); t[8] = hx(float.fromhex(t[7])); return ' '.join(t) + '\n'   # E_s := mass (drops the rounding slack)
write('E_s_understated', H2, mod(B, 0, es_under), 'COMPOSED_BOUND', exp)
def es_width(l):
    t = l.split(); t[7] = hx(0.5); t[8] = hx(0.5); return ' '.join(t) + '\n'
write('E_s_below_root_width', H2, mod(B, 0, es_width), 'MASS_UNDERSTATED', exp)
def extra_prune(l):
    t = l.split(); t[3] = 'P'; t[5:9] = [hx(0.0), hx(1.0), hx(0.0), hx(1.0)]; return ' '.join(t) + '\n'
write('box_node_claimed_pruned', H2, mod(B, bi, extra_prune), 'PRUNE_RULE', exp)
write('null_eps', H, A, 'ACCEPT', exp); write('null_force', H2, B, 'ACCEPT', exp)
with open(os.path.join(out, 'expected.tsv'), 'w') as f:
    for n, r in exp: f.write('%s\t%s\n' % (n, r))
print('seeds', len(exp))
