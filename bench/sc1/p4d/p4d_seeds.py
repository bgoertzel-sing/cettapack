#!/usr/bin/env python3
"""p4d_seeds.py (P4D): seeded bad certificates for p4d_replay.py, made from a real pln_td --cert certificate.
usage: p4d_seeds.py CERT OUTDIR   -> OUTDIR/<seed>.cert (each: the header and one answer, the first pruned one, changed
in one place) and OUTDIR/expected.tsv (seed, expected reject reason; ACCEPT for the null)."""
import sys, os, math
cert, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
hdr = None; ans = []
for l in open(cert):
    if l.startswith('P4D'): hdr = l; continue
    if l.startswith('A '): ans.append([l])
    else: ans[-1].append(l)
A = next(a for a in ans if int(a[0].split()[5]) > 0)
def hx(x): return float.hex(x)
def fh(x): return float.fromhex(x)
def up(x): return math.nextafter(x, 2.0)
exp = []
def write(name, lines, reason, h=None):
    with open(os.path.join(out, name + '.cert'), 'w') as f: f.write(h or hdr); f.writelines(lines)
    exp.append((name, reason))
def mod(i, fn):
    a = list(A); a[i] = fn(a[i]); return a
def idx(pred): return next(i for i, l in enumerate(A) if l.startswith('N ') and pred(l.split()))
def fields(fn):
    def g(l):
        t = l.split(); fn(t); return ' '.join(t) + '\n'
    return g
try: ix = idx(lambda t: t[3] == 'X')
except StopIteration: ix = None   # no exact node in the answer (the live region ends above every leaf)
ib = idx(lambda t: t[3] == 'B' and t[2] == 'M')
ip = idx(lambda t: t[3] == 'P' and t[2] == 'M')
k = int(A[0].split()[5])
def bumpx(t): w = up(fh(t[5])); t[5] = hx(w); t[6] = hx(w)
if ix is not None: write('exact_value_1ulp', mod(ix, fields(bumpx)), 'EXACT_MISMATCH')
write('root_interval_changed', mod(1, fields(lambda t: t.__setitem__(3, hx(up(fh(t[3])))))), 'ROOT_MISMATCH')
def mob(t): t[7] = hx(2e-3); t[8] = hx(2e-3)
write('mass_over_budget', mod(0, fields(mob)), 'MASS_OVER_BUDGET')
write('E_s_over_eps', mod(0, fields(lambda t: t.__setitem__(8, hx(2e-3)))), 'EPS_EXCEEDED')
a = list(A); del a[ip]; write('pruned_record_dropped', a, 'PRUNE_RULE')
write('box_conf_lower_raised_1ulp', mod(ib, fields(lambda t: t.__setitem__(7, hx(up(fh(t[7])))))), 'IV_NOT_CONTAINED')
write('mass_understated', mod(0, fields(lambda t: t.__setitem__(7, hx(fh(t[7]) / 2)))), 'MASS_UNDERSTATED')
write('influence_understated', mod(ip, fields(lambda t: t.__setitem__(4, hx(fh(t[4]) / 2)))), 'MASS_UNDERSTATED')
write('E_s_understated', mod(0, fields(lambda t: t.__setitem__(8, t[7]))), 'COMPOSED_BOUND')
def topr(t):
    t[3] = 'P'; t[5:9] = [hx(0.0), t[10], hx(0.000001), hx(1.0)]
write('box_node_claimed_pruned', mod(ib, fields(topr)), 'PRUNE_RULE')
def u2low(t): u = fh(t[10]) / 2; t[10] = hx(u); t[6] = hx(u)
write('u2_understated', mod(ip, fields(u2low)), 'U2_UNDERSTATED')
write('pruned_conf_floor_raised', mod(ip, fields(lambda t: t.__setitem__(7, hx(0.01)))), 'IV_NOT_CONTAINED')
write('clip_too_tight', mod(ib, fields(lambda t: t.__setitem__(6, t[5]))), 'IV_NOT_CONTAINED')
def kshift(t): t[5] = str(k - 1); t[6] = hx(2.0 ** -(k - 1))
write('k_shifted', mod(0, fields(kshift)), 'PRUNE_RULE')
write('gain_claimed_one', list(A), 'MASS_UNDERSTATED', hdr.replace('gain=u2', 'gain=one'))
write('null', list(A), 'ACCEPT')
with open(os.path.join(out, 'expected.tsv'), 'w') as f:
    for n, r in exp: f.write('%s\t%s\n' % (n, r))
print('seeds', len(exp))
