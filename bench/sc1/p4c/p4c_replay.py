#!/usr/bin/env python3
"""p4c_replay.py (P4C, t-2026-12-08-cettapack-sc-p4c-scale-test): independent replay of the scale test's certificates
(pln_prune --cert / --cert-force; docs/p4c-scale-test.md section 4). Standard library only. Truth-value functions and the
outward-rounded interval arithmetic in exact rationals come from bench/sc1/cert/p3a_replay.py (the P3A/P4A replayer,
written from tv_formulas.metta, sharing no code with the kernels); this file adds And (op A) boxes, the Frechet enclosure,
the depth-forced control rule and the 'nothing can be pruned' proof.

Per answer, from the DAG and the certificate:
  1. the answer's sub-DAG, structural emptiness and support, and every node's influence in exact rationals;
  2. the pruning rule: eps certificates with k = 0 must show that no prunable node has influence <= 1/2 (then no ladder
     tau = 2^-k prunes anything: PRUNE_RULE otherwise); k > 0 recomputes the pruned set at tau = 2^-k; force-D
     certificates recompute 'every prunable node at distance >= D'; the certified live and pruned sets must equal the
     recomputed ones (PRUNE_RULE);
  3. certified influence >= recomputed (MASS_UNDERSTATED); exact nodes bit for bit (EXACT_MISMATCH); every box recomputed
     outward (A: product or Frechet strength, prod-conf confidence; M/C/V/W: P4A's strength and K = 32 confidence) and
     contained in the certified box (IV_NOT_CONTAINED);
  4. pruned mass: recomputed <= certified (MASS_UNDERSTATED) and, for eps certificates, <= eps_s (MASS_OVER_BUDGET);
  5. the composed bound: certified E_s >= mass + sum iota * w_excess (Frechet A) + sum iota * slack (COMPOSED_BOUND);
     the root's certified strength width <= E_s (COMPOSITION_FALSE); eps certificates: E_s <= eps_s and the confidence
     width <= eps_c (EPS_EXCEEDED); R equals the root's box (ROOT_MISMATCH).
usage: p4c_replay.py DAG CERT [--sample N] [--seed S]   (prints one line per answer and a summary; exit 1 on any reject)"""
import sys, os, random
from fractions import Fraction
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cert'))
import p3a_replay as R

class Reject(Exception): pass

def load_dag(path):
    nodes = {}; qs = []
    with open(path) as f:
        n = int(f.readline().split()[1])
        for l in f:
            t = l.split()
            if not t: continue
            op = t[0]
            if op == 'Q': qs.append((int(t[1]), [int(x) for x in t[3:3 + int(t[2])]])); continue
            i = int(t[1])
            if op == 'L': nodes[i] = ('L', [], [float(t[2]), float(t[3])])
            elif op == 'M': nodes[i] = ('M', [int(t[2])], [float(x) for x in t[3:7]])
            elif op in 'CW': nodes[i] = (op, [int(t[2])], [float(x) for x in t[3:9]])
            elif op == 'V': nodes[i] = (op, [int(t[2])], [float(x) for x in t[3:11]])
            else: nodes[i] = (op, [int(x) for x in t[3:3 + int(t[2])]], [])
    return nodes, qs

def fh(x): return float.fromhex(x)
MP = ('M', 'C', 'V', 'W')

class Replay:
    def __init__(self, nodes, andmode):
        self.nd = nodes; self.andmode = andmode; self.semp_ = {}; self.sup_ = {}
    def br(self, i):
        op, ch, p = self.nd[i]; return R.p4a_branches(op, p)
    def semp(self, i):
        if i in self.semp_: return self.semp_[i]
        op, ch, p = self.nd[i]
        if op in ('L', 'A'): e = False
        elif op in ('M', 'C'): e = self.semp(ch[0])
        elif op in ('V', 'W'): e = self.br(i) is None or self.semp(ch[0])
        elif op == 'X': e = all(self.semp(c) for c in ch)
        else: raise Reject('UNSUPPORTED_OP %s' % op)
        self.semp_[i] = e; return e
    def sup(self, i):
        if i in self.sup_: return self.sup_[i]
        op, ch, p = self.nd[i]
        s = op in ('L', 'M', 'C', 'V', 'W', 'X', 'A') and all(0.0 <= x <= 1.0 for x in p) and all(self.sup(c) for c in ch)
        self.sup_[i] = s; return s
    def order(self, r):
        seen = set(); out = []; st = [(r, 0)]
        while st:
            i, k = st.pop()
            if k == 0:
                if i in seen: continue
                seen.add(i); st.append((i, 1))
                for c in reversed(self.nd[i][1]): st.append((c, 0))
            else: out.append(i)
        return out   # children first
    def gain(self, i):
        op = self.nd[i][0]
        if op in MP:
            b = self.br(i); return abs(Fraction(b[0][0]) - Fraction(b[1][0]))
        if op in ('A', 'X'): return Fraction(1)
        return None
    def influence(self, r, order, rule):
        """rule(v, iota, depth) -> pruned?  Returns iota, live, pruned, min influence over prunable nodes (full pass)"""
        iota = {v: Fraction(0) for v in order}; live = {r}; pr = set(); dep = {r: 0}; mn = None; inf = set()
        iota[r] = Fraction(1)
        for v in reversed(order):
            if v not in live: continue
            op, ch, p = self.nd[v]
            prunable = v != r and op != 'L' and not self.semp(v) and self.sup(v) and v not in inf
            if prunable and (mn is None or iota[v] < mn): mn = iota[v]
            if prunable and rule(v, iota[v], dep[v]): pr.add(v); continue
            if self.semp(v): continue
            g = self.gain(v)
            for c in ch:
                live.add(c); dep[c] = min(dep.get(c, 1 << 30), dep[v] + 1)
                if g is None or v in inf: inf.add(c)
                else: iota[c] += iota[v] * g
        return iota, live, pr, mn, inf
    def exact(self, i, memo):
        if i in memo: return memo[i]
        op, ch, p = self.nd[i]
        if op == 'L': v = (p[0], p[1])
        elif op == 'A':
            v = self.exact(ch[0], memo) or (0.0, 0.0)
            for c in ch[1:]: v = R.and_formula(v, self.exact(c, memo) or (0.0, 0.0))[0]
        elif op in MP:
            b = self.br(i); a = self.exact(ch[0], memo)
            v = None if (b is None or a is None) else R.ctv_modus_ponens(a, b)
        elif op == 'X':
            v = None
            for c in ch:
                w = self.exact(c, memo)
                if w is not None and (v is None or w[1] > v[1]): v = w
        else: raise Reject('UNSUPPORTED_OP %s' % op)
        memo[i] = v; return v
    def and_box(self, a, b):
        S = (R.times_lo(a[0], b[0]), R.times_hi(a[1], b[1]))
        if a[3] <= 0.0 or b[3] <= 0.0: C = (0.0, 0.0)
        else:
            tiny = 5e-324
            V1 = R.ivb_var((a[0], a[1]), (max(a[2], tiny), a[3])); V2 = R.ivb_var((b[0], b[1]), (max(b[2], tiny), b[3]))
            s1q = (R.times_lo(a[0], a[0]), R.times_hi(a[1], a[1])); s2q = (R.times_lo(b[0], b[0]), R.times_hi(b[1], b[1]))
            V = (R._lo(Fraction(R.times_lo(V1[0], V2[0])) + Fraction(R.times_lo(V1[0], s2q[0])) + Fraction(R.times_lo(s1q[0], V2[0]))),
                 R._hi(Fraction(R.times_hi(V1[1], V2[1])) + Fraction(R.times_hi(V1[1], s2q[1])) + Fraction(R.times_hi(s1q[1], V2[1]))))
            C = R.ivb_conf_from_var(S, V)
            if a[2] <= 0.0 or b[2] <= 0.0: C = (0.0, C[1])
        return (S[0], S[1], max(C[0], 0.0), min(C[1], 1.0))

def check_answer(rp, hdr, ans, rec):
    """rec: dict with A fields, R box, N lines {id: (op, kind, iota, box, wx)}"""
    r = ans['root']; order = rp.order(r)
    if hdr['force'] > 0:
        D = hdr['force']; rule = lambda v, io, d: d >= D
        if ans['k'] != -D: raise Reject('PRUNE_RULE k %d for force %d' % (ans['k'], D))
    elif ans['k'] == 0: rule = lambda v, io, d: False
    else:
        tau = Fraction(2) ** (-ans['k']); rule = lambda v, io, d: io <= tau
    full = rp.influence(r, order, lambda v, io, d: False)
    if hdr['force'] == 0 and ans['k'] == 0 and full[3] is not None and full[3] <= Fraction(1, 2):
        raise Reject('PRUNE_RULE k=0 claimed but a node has influence %s <= 1/2' % full[3])
    if Fraction(ans['minio']) > (full[3] if full[3] is not None else Fraction(10**9)) and full[3] is not None:
        raise Reject('MINIO_OVERSTATED')
    iota, live, pr, mn, inf = rp.influence(r, order, rule)
    certN = rec['N']
    if set(certN) != live: raise Reject('PRUNE_RULE live set differs (%d certified, %d recomputed)' % (len(certN), len(live)))
    if {v for v, x in certN.items() if x[1] == 'P'} != pr: raise Reject('PRUNE_RULE pruned set differs')
    if hdr['force'] == 0 and ans['k'] > 0 and not pr: raise Reject('PRUNE_RULE k > 0 but nothing pruned (the ladder gives k = 0)')
    if ans['np'] != len(pr): raise Reject('PRUNE_RULE np')
    memo = {}; box = {}; mass = Fraction(0); comp = Fraction(0)
    for v in order:
        if v not in live: continue
        op, ch, p = rp.nd[v]; cop, kind, ci, cbox, cwx = certN[v]
        if cop != op: raise Reject('DAG_BINDING node %d' % v)
        if v not in inf and Fraction(ci) < iota[v]: raise Reject('MASS_UNDERSTATED influence of node %d' % v)
        if v in pr:
            if cbox != (0.0, 1.0, 0.0, 1.0): raise Reject('IV_NOT_CONTAINED pruned node %d box' % v)
            box[v] = ('P', (0.0, 1.0, 0.0, 1.0)); mass += iota[v]; continue
        if rp.semp(v):
            if kind != 'E': raise Reject('EMPTY_MISMATCH node %d' % v)
            box[v] = ('E', None); continue
        kids = [box[c] for c in ch]
        if op == 'L' or all(k[0] in ('X', 'E') for k in kids):
            ex = rp.exact(v, memo)
            if kind != 'X' or cbox[0] != cbox[1] or cbox[2] != cbox[3] or (cbox[0], cbox[2]) != ex:
                raise Reject('EXACT_MISMATCH node %d' % v)
            box[v] = ('X', (ex[0], ex[0], ex[1], ex[1])); continue
        if kind != 'B': raise Reject('KIND node %d' % v)
        if op in MP:
            b = rp.br(v); a = kids[0][1]
            s = R.ivb_strength(b[0][0], b[1][0], (a[0], a[1])); c = R.ivb_mp_conf((a[0], a[1]), (a[2], a[3]), b[0], b[1])
            nb = (s[0], s[1], max(c[0], 0.0), min(c[1], 1.0)); slack = Fraction(2) ** -48; wx = Fraction(0)
        elif op == 'A':
            vals = [k[1] if k[0] != 'E' else (0.0, 0.0, 0.0, 0.0) for k in kids]
            acc = vals[0]
            for w in vals[1:]: acc = rp.and_box(acc, w)
            wx = Fraction(0)
            if rp.andmode == 'frechet':
                k = len(vals); lo = sum(Fraction(w[0]) for w in vals) - (k - 1); hi = min(w[1] for w in vals)
                ws = sum(Fraction(w[1]) - Fraction(w[0]) for w in vals)
                acc = (max(0.0, R._lo(lo)), hi, acc[2], acc[3]); wx = max(Fraction(0), Fraction(acc[1]) - Fraction(acc[0]) - ws)
            nb = acc; slack = (len(ch) - 1) * Fraction(2) ** -51
        else: raise Reject('UNSUPPORTED_BOX op %s' % op)
        if not (cbox[0] <= nb[0] and nb[1] <= cbox[1] and cbox[2] <= nb[2] and nb[3] <= cbox[3]):
            raise Reject('IV_NOT_CONTAINED node %d certified %r recomputed %r' % (v, cbox, nb))
        box[v] = ('B', cbox)
        comp += iota[v] * (wx + slack)
    if Fraction(ans['mass']) < mass: raise Reject('MASS_UNDERSTATED pruned mass')
    Es = Fraction(ans['Es'])
    if Es < mass + comp: raise Reject('COMPOSED_BOUND certified E_s below the recomputed sum')
    root = certN[r]
    if rec['R'] is not None and tuple(rec['R']) != root[3]: raise Reject('ROOT_MISMATCH')
    sw = Fraction(root[3][1]) - Fraction(root[3][0]); cw = Fraction(root[3][3]) - Fraction(root[3][2])
    if sw > Es: raise Reject('COMPOSITION_FALSE root width %s > E_s' % float(sw))
    if hdr['force'] == 0:
        if mass > Fraction(hdr['es']) or Fraction(ans['mass']) > Fraction(hdr['es']): raise Reject('MASS_OVER_BUDGET')
        if Es > Fraction(hdr['es']) or cw > Fraction(hdr['ec']): raise Reject('EPS_EXCEEDED')
    return dict(np=len(pr), mass=float(mass), Es=float(Es), sw=float(sw), cw=float(cw), live=len(live))

def parse_cert(path):
    hdr = None; answers = []; cur = None
    for l in open(path):
        t = l.split()
        if t[0] == 'P4C':
            hdr = dict(spec=t[1], andmode=t[2].split('=')[1], es=fh(t[3]), ec=fh(t[4]), force=int(fh(t[5])))
        elif t[0] == 'A':
            cur = dict(qi=int(t[1]), j=int(t[2]), root=int(t[3]), kind=t[4], k=int(t[5]), tau=fh(t[6]), mass=fh(t[7]), Es=fh(t[8]),
                       np=int(t[9]), nb=int(t[10]), minio=fh(t[11]), R=None, N={}); answers.append(cur)
        elif t[0] == 'R': cur['R'] = [fh(x) for x in t[3:7]]
        elif t[0] == 'N': cur['N'][int(t[1])] = (t[2], t[3], fh(t[4]), tuple(fh(x) for x in t[5:9]), fh(t[9]))
    return hdr, answers

def main(argv):
    dag, cert = argv[1], argv[2]
    n = int(argv[argv.index('--sample') + 1]) if '--sample' in argv else 0
    seed = int(argv[argv.index('--seed') + 1]) if '--seed' in argv else 20261208
    nodes, qs = load_dag(dag); hdr, answers = parse_cert(cert)
    if hdr is None or hdr['spec'] != 'spec=p4c-iv-1': print('REJECT header'); return 1
    if n and n < len(answers): answers = random.Random(seed).sample(answers, n)
    rp = Replay(nodes, hdr['andmode']); ok = 0; bad = 0
    for a in answers:
        try:
            s = check_answer(rp, hdr, a, a); ok += 1
            print('ACCEPT q%d root %d np %d mass %.6g E_s %.6g sw %.6g cw %.6g live %d' % (a['qi'], a['root'], s['np'], s['mass'], s['Es'], s['sw'], s['cw'], s['live']))
        except Reject as e:
            bad += 1; print('REJECT q%d root %d %s' % (a['qi'], a['root'], e))
    print('SUMMARY %s and=%s force=%d eps_s=%g eps_c=%g answers=%d accepted=%d rejected=%d' % (cert, hdr['andmode'], hdr['force'], hdr['es'], hdr['ec'], len(answers), ok, bad))
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv))
