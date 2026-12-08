#!/usr/bin/env python3
"""gen_w4d.py (P4D, t-2026-12-08-cettapack-sc-p4d-weak-family): a weak-strength variant of S1's gen_w4.py (benchgen shape)
for the scale test of certified pruning. docs/p4d-weak-family.md section 2.

Same statement shapes as bench/s0/gen_workloads.gen_benchgen (BenchFact base facts, (Implication (And p1 .. pW) concl)
rules with a CTV, tracked BenchPLNAtom copies and the three meta facts per rule). Three changes, all named here:
  1. strengths below 1: base facts (STV s c) and rule P branches (STV p c) with s, p ~ U[--s-lo, --s-hi] (default
     [0.5, 0.95]; w2 draws fact and implication strengths from U[0.45, 0.98]); the N branch is a base rate
     (STV b 1.0), b ~ U[--n-lo, --n-hi] (default [0.05, 0.3]; benchgen and w2 use (STV 0.0 1.0); see the doc: with
     N = 0 a deep conjunctive tree drives every conclusion's strength towards 0 and underflows).
  2. sharing: --pool subtrees of depth --pool-depth (benchgen's W-ary rule tree over W^depth base facts, one per pool
     index) and --queries targets, each a W-ary rule tree of depth --top-depth whose W^top-depth level-0 premises are
     distinct pool roots drawn at random. Each query's closure is a tree; queries share pool subtrees.
  3. no noise statements (benchgen's noise never enters a closure).
Confidences: benchgen's conf(rng) (U[0.45, 0.98], 4 decimals). Randomness: one random.Random per pool subtree and per
query, seeded by the strings 'SEED/pool/p' and 'SEED/query/q', so the metta and the DAG can be written in any order.

Outputs:
  --metta FILE   the workload (compileadd statements, then one query per target), for the chainer and t_exp
  --dag FILE --map FILE
                 the DAG and map as t_exp (bench/sc1/cpx, hash-consing on) prints them for --metta: nodes in order of
                 first occurrence in the per-query post-order, pool subtrees shared. Written directly so that families
                 too large for t_exp can be emitted; p4d_family.sh checks equality with t_exp's export on pilot sizes.
usage: gen_w4d.py [--width 3] [--pool-depth 10] [--top-depth 3] [--pool 54] [--queries 200] [--seed 20261208]
                  [--metta F] [--dag F --map F]"""
import argparse, random, sys

B = 's1Bench'; KB = 'kb'; NL = chr(10)

def conf(rng):
    return round(rng.uniform(0.45, 0.98), 4)

class Fam:
    def __init__(self, a):
        self.a = a; self.W = a.width
    def strength(self, rng, lo, hi):
        return round(rng.uniform(lo, hi), 4)
    def rule(self, rng):
        a = self.a; return (self.strength(rng, a.s_lo, a.s_hi), conf(rng), self.strength(rng, a.n_lo, a.n_hi))
    def pool(self, p):
        a = self.a; W, D = self.W, a.pool_depth; rng = random.Random('%d/pool/%d' % (a.seed, p))
        leaves = [(self.strength(rng, a.s_lo, a.s_hi), conf(rng)) for _ in range(W ** D)]
        rules = {}
        for level in range(1, D + 1):
            for idx in range(1, W ** (D - level) + 1):
                rules[(level, idx)] = self.rule(rng)
        return leaves, rules
    def query(self, q):
        a = self.a; W, T = self.W, a.top_depth; rng = random.Random('%d/query/%d' % (a.seed, q))
        picks = [p + 1 for p in rng.sample(range(a.pool), W ** T)]
        rules = {}
        for level in range(1, T + 1):
            for idx in range(1, W ** (T - level) + 1):
                rules[(level, idx)] = self.rule(rng)
        return picks, rules

def ctv(r):
    return '(CTV (STV %s %s) (STV %s 1.0))' % (r[0], r[1], r[2])

def fact(p, idx): return '(BenchFact %s %d %d)' % (B, p, idx)
def pnode(p, level, idx): return fact(p, idx) if level == 0 else '(BenchNode %s %d %d %d)' % (B, p, level, idx)
def tnode(fam, q, level, idx):
    return '(BenchTarget %s %d)' % (B, q) if level == fam.a.top_depth else '(BenchTop %s %d %d %d)' % (B, q, level, idx)

def write_metta(fam, out):
    a = fam.a; W = fam.W
    def add(s): out.write('!(compileadd %s %s)%s' % (KB, s, NL))
    def tracked(tag, s): add(s); add('(: (bench-pln-atom %s %s) (BenchPLNAtom %s %s) (STV 1.0 1.0))' % (B, tag, B, s))
    def meta(prf, typ): add('(: %s %s (STV 1.0 1.0))' % (prf, typ))
    def seq(items): return items[0] if len(items) == 1 else '(And %s)' % ' '.join(items)
    params = ' '.join('%s=%s' % kv for kv in sorted(vars(a).items()) if kv[0] not in ('metta', 'dag', 'map'))
    out.write(';; w4d (P4D gen_w4d.py) %s%s;; synthetic data only (cettapack P4D); do not edit, regenerate%s!(import! &self ../petta_chainer)%s%s' % (params, NL, NL, NL, NL))
    for p in range(1, a.pool + 1):
        leaves, rules = fam.pool(p)
        for idx, (s, c) in enumerate(leaves, 1):
            tracked('(base-fact %d %d)' % (p, idx), '(: (bench-base-fact %s %d %d) %s (STV %s %s))' % (B, p, idx, fact(p, idx), s, c))
        for (level, idx), r in sorted(rules.items()):
            prem = [pnode(p, level - 1, (idx - 1) * W + k) for k in range(1, W + 1)]
            meta('(bench-main-meta %s %d %d %d)' % (B, p, level, idx), '(BenchMainRule %s %d %d %d %d)' % (B, p, level, idx, W))
            meta('(bench-main-premise-meta %s %d %d %d)' % (B, p, level, idx), '(BenchMainPremiseCount %s %d %d %d %d)' % (B, p, level, idx, W))
            meta('(bench-main-conf %s %d %d %d)' % (B, p, level, idx), '(BenchMainConf %s %d %d %d %s)' % (B, p, level, idx, r[1]))
            tracked('(main-rule %d %d %d)' % (p, level, idx), '(: (bench-main-rule %s %d %d %d) (Implication %s %s) %s)'
                    % (B, p, level, idx, seq(prem), pnode(p, level, idx), ctv(r)))
    for q in range(1, a.queries + 1):
        picks, rules = fam.query(q)
        for (level, idx), r in sorted(rules.items()):
            if level == 1: prem = [pnode(picks[(idx - 1) * W + k - 1], a.pool_depth, 1) for k in range(1, W + 1)]
            else: prem = [tnode(fam, q, level - 1, (idx - 1) * W + k) for k in range(1, W + 1)]
            tracked('(top-rule %d %d %d)' % (q, level, idx), '(: (bench-top-rule %s %d %d %d) (Implication %s %s) %s)'
                    % (B, q, level, idx, seq(prem), tnode(fam, q, level, idx), ctv(r)))
    out.write(NL)
    for q in range(1, a.queries + 1):
        out.write('!(collapse (query 1000 %s (: $prf (BenchTarget %s %d) $tv)))%s' % (KB, B, q, NL))

def write_dag(fam, dagf, mapf):
    a = fam.a; W = fam.W; df = open(dagf + '.body', 'w'); mf = open(mapf, 'w'); cnt = [0]; proot = {}; amemo = {}
    def new(line, label):
        if label == 'and':   # hash-consing: an And node with the same children is one node (op, children, label equal)
            if line in amemo: return amemo[line]
        i = cnt[0]; cnt[0] += 1; df.write(line % i); df.write(NL); mf.write('%d %s%s' % (i, label, NL))
        if label == 'and': amemo[line] = i
        return i
    def emit_pool(p):
        leaves, rules = fam.pool(p)
        def node(level, idx):
            if level == 0:
                s, c = leaves[idx - 1]
                return new('L %%d %s %s' % (s, c), '(bench-base-fact %s %d %d) = %s' % (B, p, idx, fact(p, idx)))
            ch = [node(level - 1, (idx - 1) * W + k) for k in range(1, W + 1)]
            r = rules[(level, idx)]
            aid = new('A %%d %d %s' % (W, ' '.join(map(str, ch))), 'and')
            return new('M %%d %d %s %s %s 1.0' % (aid, r[0], r[1], r[2]), 'by (bench-main-rule %s %d %d %d) = %s' % (B, p, level, idx, pnode(p, level, idx)))
        return node(a.pool_depth, 1)
    qroots = []
    for q in range(1, a.queries + 1):
        picks, rules = fam.query(q)
        def tn(level, idx):
            if level == 0:
                p = picks[idx - 1]
                if p not in proot: proot[p] = emit_pool(p)
                return proot[p]
            ch = [tn(level - 1, (idx - 1) * W + k) for k in range(1, W + 1)]
            r = rules[(level, idx)]
            aid = new('A %%d %d %s' % (W, ' '.join(map(str, ch))), 'and')
            return new('M %%d %d %s %s %s 1.0' % (aid, r[0], r[1], r[2]), 'by (bench-top-rule %s %d %d %d) = %s' % (B, q, level, idx, tnode(fam, q, level, idx)))
        qroots.append(tn(a.top_depth, 1))
    for q in range(a.queries): mf.write('Q %d %s@q%d (BenchTarget %s %d) exp []%s' % (q, KB, q, B, q + 1, NL))
    df.close(); mf.close()
    with open(dagf, 'w') as f:
        f.write('N %d%s' % (cnt[0], NL))
        with open(dagf + '.body') as g:
            while True:
                b = g.read(1 << 24)
                if not b: break
                f.write(b)
        for q, r in enumerate(qroots): f.write('Q %d 1 %d%s' % (q, r, NL))
    import os; os.remove(dagf + '.body')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, default=20261208)
    ap.add_argument('--width', type=int, default=3)
    ap.add_argument('--pool-depth', type=int, default=10)
    ap.add_argument('--top-depth', type=int, default=3)
    ap.add_argument('--pool', type=int, default=54)
    ap.add_argument('--queries', type=int, default=200)
    ap.add_argument('--s-lo', type=float, default=0.5); ap.add_argument('--s-hi', type=float, default=0.95)
    ap.add_argument('--n-lo', type=float, default=0.05); ap.add_argument('--n-hi', type=float, default=0.3)
    ap.add_argument('--metta'); ap.add_argument('--dag'); ap.add_argument('--map')
    a = ap.parse_args()
    if a.width ** a.top_depth > a.pool: sys.exit('gen_w4d: --pool must be >= width^top-depth (distinct picks per query)')
    fam = Fam(a)
    if a.metta:
        with open(a.metta, 'w') as f: write_metta(fam, f)
    if a.dag: write_dag(fam, a.dag, a.map or a.dag + '.map')

if __name__ == '__main__':
    main()
