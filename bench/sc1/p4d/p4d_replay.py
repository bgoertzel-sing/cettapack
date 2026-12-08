#!/usr/bin/env python3
"""p4d_replay.py (P4D, t-2026-12-08-cettapack-sc-p4d-weak-family): independent replay of pln_td certificates (spec
p4d-td-1; docs/p4d-weak-family.md section 4). Standard library only. Truth-value functions and the outward-rounded
interval arithmetic in exact rationals come from bench/sc1/cert/p3a_replay.py (the P3A/P4A replayer, written from
tv_formulas.metta, sharing no code with the kernels), with one substitution named here: conf_from_var is enclosed
monotonically ([f(n_lo), f(n_hi)] for f(n) = n/(n+800), increasing), as pln_td's td_cfv does, instead of P4A's
decoupled [n_lo/(n_hi+800), n_hi/(n_lo+800)]; f is evaluated in exact rationals and rounded once. This module sets
R.ivb_conf_from_var to that function; nothing else in p3a_replay changes.

The DAG is read once: a byte-offset index of every node line plus the domain guard (every node L, A or M, every L
strength/confidence and M branch parameter in [0, 1]); nodes are parsed on demand, so a 10M-node family fits.
Per answer (k > 0, a pruned answer), from the DAG and the certificate:
  1. every record's op equals the DAG's (DAG_BINDING); its certified U2 is >= the U2 recomputed in rationals from the
     node's own parameters and its descendants' (U2_UNDERSTATED), and <= 1;
  2. top-down from the root with the certified U2 values as the And gains (prod_{i != j} U2(ci); 1 under gain=one) and
     |P.s - N.s| for M: every reached node is reached once (NOT_A_TREE); its certified influence is >= the recomputed
     one, in rationals (MASS_UNDERSTATED); a non-root, non-L node is certified pruned iff its certified influence is
     <= tau = 2^-k (PRUNE_RULE); the certificate's records are exactly the reached nodes (PRUNE_RULE);
  3. pruned boxes are exactly [0, U2] x [floor, 1] (floor 0.000001 for M, else 0; IV_NOT_CONTAINED); L and all-exact
     nodes bit for bit (EXACT_MISMATCH); every other box recomputed outward from the certified child boxes (M: P4A
     strength, clipped to the certified U2, and the K = 32 confidence; A: product fold or Frechet strength, prod-conf
     confidence) and contained in the certified box (IV_NOT_CONTAINED);
  4. mass: recomputed (sum of recomputed influences of pruned nodes) <= certified <= eps_s (MASS_UNDERSTATED,
     MASS_OVER_BUDGET);
  5. composition: for each A box, wx = max(0, width - sum_j g_j width(cj)) on the certified boxes, in rationals;
     certified E_s >= mass + sum iota (wx + slack) (slack: M 2^-48, A (k-1) 2^-51) (COMPOSED_BOUND); the root's
     strength width <= E_s (COMPOSITION_FALSE); E_s <= eps_s and confidence width <= eps_c (EPS_EXCEEDED); R equals the
     root's box (ROOT_MISMATCH).
Exact answers (k = 0) carry no node records; they are checked bit for bit against the oracle by p4c_table.py.
usage: p4d_replay.py DAG CERT [CERT ..] [--sample N] [--seed S]   (one line per answer and a summary per certificate;
exit 1 on any reject; the DAG is indexed once)"""
import sys, os, random, mmap
from array import array
from fractions import Fraction
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cert'))
import p3a_replay as R

class Reject(Exception): pass

def cfv_mono(s, var):
    mv = R.ivb_clipped_spread(*s)
    if var[1] <= 0.0:
        return 0.9999, 0.9999
    v = (min(var[0], mv[0]), min(var[1], mv[1]))
    if v[0] <= 0.0:
        out = [0.000001, 1.0]
    else:
        n0 = R.minus_lo(R.over_lo(mv[0], v[1]), 1.0)
        n1 = R.minus_hi(R.over_hi(mv[1], v[0]), 1.0)
        # f(n) = n/(n+800) at the rounded n ends, in exact rationals, rounded outward once (at least as tight as the
        # kernel's add_up/div_dn pair, and sound: n0 <= n <= n1 and f is increasing)
        out = [0.000001 if n0 <= 0.0 else max(0.000001, R._lo(Fraction(n0) / (Fraction(n0) + 800))),
               0.000001 if n1 <= 0.0 else max(0.000001, R._hi(Fraction(n1) / (Fraction(n1) + 800)))]
    if var[0] <= 0.0:
        out = [min(out[0], 0.9999), max(out[1], 0.9999)]
    return out[0], out[1]
R.ivb_conf_from_var = cfv_mono

TWO51 = Fraction(1, 2 ** 51); ONE52 = 1 + Fraction(1, 2 ** 52); SL_M = Fraction(1, 2 ** 48); SL_A = Fraction(1, 2 ** 51)
FLOOR_M = 0.000001

class Dag:
    def __init__(self, path):
        f = open(path, 'rb'); self.mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        first = self.mm.readline().split(); self.n = int(first[1]); self.off = array('q', bytes(8 * self.n))
        self.guard = True; self.guard_why = ''; pos = self.mm.tell(); mm = self.mm; seen = 0
        while True:
            line = mm.readline()
            if not line: break
            t = line.split()
            if not t: pos = mm.tell(); continue
            op = t[0]
            if op == b'Q': pos = mm.tell(); continue
            i = int(t[1]); self.off[i] = pos; seen += 1
            if op == b'L': ps = t[2:4]
            elif op == b'M': ps = t[3:7]
            elif op == b'A': ps = []
            else: ps = None
            if ps is None: self.guard = False; self.guard_why = 'op %s at %d' % (op.decode(), i)
            else:
                for x in ps:
                    v = float(x)
                    if not (0.0 <= v <= 1.0): self.guard = False; self.guard_why = 'parameter %s at %d' % (x.decode(), i)
            pos = mm.tell()
        if seen != self.n: self.guard = False; self.guard_why = 'node count %d != N %d' % (seen, self.n)
        self.cache = {}
    def node(self, i):
        if i in self.cache: return self.cache[i]
        self.mm.seek(self.off[i]); t = self.mm.readline().split(); op = t[0].decode()
        if int(t[1]) != i: raise Reject('DAG_INDEX %d' % i)
        if op == 'L': v = ('L', [], [float(t[2]), float(t[3])])
        elif op == 'M': v = ('M', [int(t[2])], [float(x) for x in t[3:7]])
        elif op == 'A': v = ('A', [int(x) for x in t[3:3 + int(t[2])]], [])
        else: raise Reject('UNSUPPORTED_OP %s' % op)
        self.cache[i] = v; return v

class Replay:
    def __init__(self, dag, andmode, gain):
        self.d = dag; self.andmode = andmode; self.gain_one = gain == 'one'; self.u2c = {}; self.ex = {}
    def U0(self, i):
        op, ch, p = self.d.node(i)
        if op == 'L': return Fraction(p[0])
        if op == 'M': return min(Fraction(1), max(Fraction(p[0]), Fraction(p[2])) + TWO51)
        return Fraction(1)
    def U1(self, i):
        op, ch, p = self.d.node(i)
        if op != 'A': return self.U0(i)
        u = self.U0(ch[0])
        for c in ch[1:]: u = u * self.U0(c) * ONE52
        return min(Fraction(1), u)
    def U2(self, i):
        if i in self.u2c: return self.u2c[i]
        op, ch, p = self.d.node(i)
        if op == 'L': u = Fraction(p[0])
        elif op == 'M':
            a = self.U1(ch[0]); P, N = Fraction(p[0]), Fraction(p[2])
            u = min(Fraction(1), max(N, P * a + N * (1 - a)) + TWO51)
        else: u = Fraction(1)
        self.u2c[i] = u; return u
    def exact(self, v, kids):
        """exact value of v from its children's exact values (the kernel's fold orders)"""
        op, ch, p = self.d.node(v)
        if op == 'L': return (p[0], p[1])
        if op == 'A':
            r = kids[0]
            for x in kids[1:]: r = R.and_formula(r, x)[0]
            return r
        return R.ctv_modus_ponens(kids[0], R.p4a_branches('M', p))
    def and_box(self, a, b):
        S = (R.times_lo(a[0], b[0]), R.times_hi(a[1], b[1]))
        if a[3] <= 0.0 or b[3] <= 0.0: C = (0.0, 0.0)
        else:
            tiny = 5e-324
            V1 = R.ivb_var((a[0], a[1]), (max(a[2], tiny), a[3])); V2 = R.ivb_var((b[0], b[1]), (max(b[2], tiny), b[3]))
            s1q = (R.times_lo(a[0], a[0]), R.times_hi(a[1], a[1])); s2q = (R.times_lo(b[0], b[0]), R.times_hi(b[1], b[1]))
            # the kernel's operation order (V1V2 + (V1 s2^2 + s1^2 V2), each step rounded outward), so V equals the
            # kernel's bit for bit; one rounding of the whole sum (P4C's replay) is tighter in V but, through the
            # outward-rounded n/(n+800), can end one ulp looser in the confidence bound (found by the pilot gate)
            V = (R.plus_lo(R.times_lo(V1[0], V2[0]), R.plus_lo(R.times_lo(V1[0], s2q[0]), R.times_lo(s1q[0], V2[0]))),
                 R.plus_hi(R.times_hi(V1[1], V2[1]), R.plus_hi(R.times_hi(V1[1], s2q[1]), R.times_hi(s1q[1], V2[1]))))
            C = cfv_mono(S, V)
            if a[2] <= 0.0 or b[2] <= 0.0: C = (0.0, C[1])
        return (S[0], S[1], max(C[0], 0.0), min(C[1], 1.0))

def check_answer(rp, hdr, ans):
    r = ans['root']; recs = ans['N']; k = ans['k']
    if k <= 0: raise Reject('NOT_PRUNED (exact answers are checked against the oracle)')
    tau = Fraction(2) ** (-k)
    if Fraction(ans['tau']) != tau: raise Reject('PRUNE_RULE tau %r for k %d' % (ans['tau'], k))
    for v, x in recs.items():
        op = rp.d.node(v)[0]
        if x['op'] != op: raise Reject('DAG_BINDING node %d' % v)
        if not (Fraction(x['u2']) >= rp.U2(v)) or x['u2'] > 1.0: raise Reject('U2_UNDERSTATED node %d' % v)
    if r not in recs or recs[r]['kind'] not in ('B', 'X'): raise Reject('PRUNE_RULE root record')
    iota = {r: Fraction(1)}; pre = []; st = [r]; reached = {r}
    while st:
        v = st.pop(); pre.append(v); x = recs.get(v)
        if x is None: raise Reject('PRUNE_RULE node %d reached but not certified' % v)
        op, ch, p = rp.d.node(v); ci = Fraction(x['iota'])
        if ci < iota[v]: raise Reject('MASS_UNDERSTATED influence of node %d' % v)
        if v != r and op != 'L':
            if (x['kind'] == 'P') != (ci <= tau): raise Reject('PRUNE_RULE node %d kind %s influence %r tau 2^-%d' % (v, x['kind'], x['iota'], k))
        elif x['kind'] == 'P': raise Reject('PRUNE_RULE node %d (root or L) pruned' % v)
        if x['kind'] == 'P' or op == 'L': continue
        if op == 'M': gs = [abs(Fraction(p[0]) - Fraction(p[2]))]
        else:
            us = []
            for c in ch:
                if c not in recs: raise Reject('PRUNE_RULE child %d of %d not certified' % (c, v))
                us.append(Fraction(recs[c]['u2']))
            gs = []
            for j in range(len(ch)):
                g = Fraction(1)
                if not rp.gain_one:
                    for i2, u in enumerate(us):
                        if i2 != j: g *= u
                gs.append(g)
        for c, g in zip(ch, gs):
            if c in reached: raise Reject('NOT_A_TREE node %d reached twice' % c)
            reached.add(c); iota[c] = iota[v] * g; st.append(c)
    if set(recs) != reached: raise Reject('PRUNE_RULE %d certified records not reached' % len(set(recs) - reached))
    box = {}; xv = {}; mass = Fraction(0); comp = Fraction(0); npr = 0
    for v in reversed(pre):
        op, ch, p = rp.d.node(v); x = recs[v]; cb = x['box']
        if x['kind'] == 'P':
            want = (0.0, x['u2'], FLOOR_M if op == 'M' else 0.0, 1.0)
            if cb != want: raise Reject('IV_NOT_CONTAINED pruned node %d box %r' % (v, cb))
            box[v] = cb; mass += iota[v]; npr += 1; continue
        if op == 'L' or all(c in xv for c in ch):
            ex = rp.exact(v, [xv[c] for c in ch])
            if x['kind'] != 'X' or cb != (ex[0], ex[0], ex[1], ex[1]): raise Reject('EXACT_MISMATCH node %d' % v)
            xv[v] = ex; box[v] = cb; continue
        if x['kind'] != 'B': raise Reject('KIND node %d' % v)
        kids = [box[c] for c in ch]
        if op == 'M':
            a = kids[0]; pos, neg = R.p4a_branches('M', p)
            s = R.ivb_strength(pos[0], neg[0], (a[0], a[1])); c = R.ivb_mp_conf((a[0], a[1]), (a[2], a[3]), pos, neg)
            nb = (s[0], min(s[1], x['u2']), max(c[0], 0.0), min(c[1], 1.0)); wx = Fraction(0); slack = SL_M
        else:
            acc = kids[0]
            for w in kids[1:]: acc = rp.and_box(acc, w)
            if rp.andmode == 'frechet':
                kk = len(kids); lo = sum(Fraction(w[0]) for w in kids) - (kk - 1); hi = min(w[1] for w in kids)
                acc = (max(0.0, R._lo(lo)), hi, acc[2], acc[3])
            nb = acc
            us = [Fraction(recs[c]['u2']) for c in ch]; gw = Fraction(0)
            for j, w in enumerate(kids):
                g = Fraction(1)
                if not rp.gain_one:
                    for i2, u in enumerate(us):
                        if i2 != j: g *= u
                gw += g * (Fraction(w[1]) - Fraction(w[0]))
            wx = max(Fraction(0), Fraction(cb[1]) - Fraction(cb[0]) - gw); slack = (len(ch) - 1) * SL_A
        if not (cb[0] <= nb[0] and nb[1] <= cb[1] and cb[2] <= nb[2] and nb[3] <= cb[3]):
            raise Reject('IV_NOT_CONTAINED node %d certified %r recomputed %r' % (v, cb, nb))
        box[v] = cb; comp += iota[v] * (wx + slack)
    if npr != ans['np']: raise Reject('PRUNE_RULE np')
    if Fraction(ans['mass']) < mass: raise Reject('MASS_UNDERSTATED pruned mass')
    if mass > Fraction(hdr['es']) or Fraction(ans['mass']) > Fraction(hdr['es']): raise Reject('MASS_OVER_BUDGET')
    Es = Fraction(ans['Es'])
    if Es < mass + comp: raise Reject('COMPOSED_BOUND certified E_s below the recomputed sum')
    rb = recs[r]['box']
    if tuple(ans['R']) != rb: raise Reject('ROOT_MISMATCH')
    sw = Fraction(rb[1]) - Fraction(rb[0]); cw = Fraction(rb[3]) - Fraction(rb[2])
    if sw > Es: raise Reject('COMPOSITION_FALSE root width %s > E_s' % float(sw))
    if Es > Fraction(hdr['es']) or cw > Fraction(hdr['ec']): raise Reject('EPS_EXCEEDED')
    return dict(np=npr, mass=float(mass), Es=float(Es), sw=float(sw), cw=float(cw), live=len(recs))

def fh(x): return float.fromhex(x)

def parse_cert(path):
    hdr = None; answers = []; cur = None
    for l in open(path):
        t = l.split()
        if not t: continue
        if t[0] == 'P4D':
            hdr = dict(spec=t[1], andmode=t[2].split('=')[1], gain=t[3].split('=')[1], es=fh(t[4]), ec=fh(t[5]))
        elif t[0] == 'A':
            cur = dict(qi=int(t[1]), j=int(t[2]), root=int(t[3]), k=int(t[5]), tau=fh(t[6]), mass=fh(t[7]), Es=fh(t[8]),
                       np=int(t[9]), nb=int(t[10]), R=None, N={}); answers.append(cur)
        elif t[0] == 'R': cur['R'] = [fh(x) for x in t[3:7]]
        elif t[0] == 'N':
            cur['N'][int(t[1])] = dict(op=t[2], kind=t[3], iota=fh(t[4]), box=tuple(fh(x) for x in t[5:9]), wx=fh(t[9]), u2=fh(t[10]))
    return hdr, answers

def main(argv):
    n = int(argv[argv.index('--sample') + 1]) if '--sample' in argv else 0
    seed = int(argv[argv.index('--seed') + 1]) if '--seed' in argv else 20261208
    pos = [a for i, a in enumerate(argv[1:], 1) if not a.startswith('--') and argv[i - 1] not in ('--sample', '--seed')]
    d = Dag(pos[0])
    if not d.guard: print('REJECT DOMAIN_GUARD %s' % d.guard_why); return 1
    rc = 0
    for cert in pos[1:]:
        rc |= replay_one(d, cert, n, seed)
    return rc

def replay_one(d, cert, n, seed):
    hdr, answers = parse_cert(cert)
    if hdr is None or hdr['spec'] != 'spec=p4d-td-1': print('REJECT header'); print('SUMMARY %s header rejected' % cert); return 1
    pruned = [a for a in answers if a['k'] > 0]; exact = len(answers) - len(pruned)
    if n and n < len(pruned): pruned = random.Random(seed).sample(pruned, n)
    rp = Replay(d, hdr['andmode'], hdr['gain']); ok = 0; bad = 0
    for a in pruned:
        try:
            s = check_answer(rp, hdr, a); ok += 1
            print('ACCEPT q%d root %d k %d np %d mass %.6g E_s %.6g sw %.6g cw %.6g records %d' % (a['qi'], a['root'], a['k'], s['np'], s['mass'], s['Es'], s['sw'], s['cw'], s['live']))
        except Reject as e:
            bad += 1; print('REJECT q%d root %d %s' % (a['qi'], a['root'], e))
        sys.stdout.flush()
    print('SUMMARY %s and=%s gain=%s eps_s=%g eps_c=%g answers=%d pruned_checked=%d accepted=%d rejected=%d exact_not_replayed=%d'
          % (cert, hdr['andmode'], hdr['gain'], hdr['es'], hdr['ec'], len(answers), len(pruned), ok, bad, exact))
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv))
