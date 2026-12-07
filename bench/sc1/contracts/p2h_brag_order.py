#!/usr/bin/env python3
"""P2H: brag's trace-fitted fold order, recorded so that a certificate can carry it (plan Phase 2 (d), Phase 3 risk).

brag (base_rate_acceptance_game_pettachainer) reads, per contract X, the base rate of XProbePaysOff folded over its
children: the signal fact first, then one modus-ponens child per XGood observation, the true ones (0.8, ..) before the false
ones (0.1, ..) -- facts in KB order, then derived children by strength high to low. That order was fitted to the chainer
trace (bench/s2/eq/f2: ordtest3.out, README CAVEAT), not derived from chainer source, and the float sums depend on it.
The production exporter uses the same order for every P9 fold (export_kb3 p9_side: dv.sort by -strength, fact index), and
P2H records it in each pack's decl.json (folds: kind p9-fold, order p9-fitted, order_src trace-fitted, children in order).
brag's own production export is empty (its queries sit inside a definition), so its folds exist only in the S2 f2 artifact
r1u.dag, baked into the V nodes' base-rate constants without a label. This script writes their order record and replays
each fold in the recorded order against the r1u.dag constants (bit-exact), and in two other orders (reversed derived
children; derived false-before-true), which must not all agree -- i.e. the order is load-bearing.
Inputs: r1u.dag (V lines), the MP child TVs and observation counts of bench/s2/trace/brag_fold_check.py (copied below).
usage: p2h_brag_order.py R1U.DAG OUT.json"""
import sys, json
T = (0.8, 0.8999999997518513); F = (0.1, 0.8999999995588468); SIG = (0.9, 0.8)   # brag_fold_check.py
obs = {'Reliable': (9, 1), 'Cheap': (7, 3), 'HighVolume': (9, 1), 'Fast': (2, 8), 'Local': (1, 9), 'Fragile': (0, 10)}
order_names = ['Reliable', 'Cheap', 'HighVolume', 'Fast', 'Local', 'Fragile']   # r1u.map: V nodes 1,4,7,10,13,16 in this order
def fold(ch):
    w = 0.0; cs = 0.0
    for s, c in ch: w += s * c; cs += c
    return (w / cs, cs / (cs + 800))
V = [l.split() for l in open(sys.argv[1]) if l.startswith('V ')]
recs = []; ok = 0
for X, v in zip(order_names, V):
    t, f = obs[X]; bb = (float(v[5]), float(v[6]))
    fitted = [('signal_' + X, SIG)] + [('mp_true_%d' % i, T) for i in range(t)] + [('mp_false_%d' % i, F) for i in range(f)]
    r = fold([tv for _, tv in fitted])
    alt1 = fold([SIG] + [F] * f + [T] * t)            # derived children false before true
    alt2 = fold([T] * t + [F] * f + [SIG])            # signal fact last
    ex = r == bb; ok += ex
    recs.append(dict(fold='%sProbePaysOff' % X, r1u_node=int(v[1]), kind='p9-fold', order='p9-fitted', order_src='trace-fitted (bench/s2/eq/f2/ordtest3.out)',
                     children=[n for n, _ in fitted], child_tvs=[list(tv) for _, tv in fitted], value=list(r), r1u_value=list(bb), bit_exact=ex,
                     other_orders_bit_exact=[alt1 == bb, alt2 == bb]))
json.dump(dict(p2h='brag-fold-order-1', source=sys.argv[1], folds=recs), open(sys.argv[2], 'w'), indent=1, sort_keys=True)
dep = sum(1 for r in recs if not all(r['other_orders_bit_exact']))
print('BRAG_FOLD_ORDER recorded=%d bit_exact_in_recorded_order=%d/%d folds_where_another_order_differs=%d' % (len(recs), ok, len(recs), dep))
sys.exit(0 if ok == len(recs) else 1)
