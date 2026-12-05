# p2a review 1 fixes (exporter f63e265, coverage e7280c6)

## Finding 1, (b) fold order: proof replaces the 4-order check
export_kb3.py order_free(ft): ft = the fold's terms (pattern facts and derived MP proofs, (s, c) as the fold computes them).
Routed only if one of these holds:
1. exact grain: every s*c and every c is a multiple of 2^-e, and sum|x| * 2^e < 2^53. Every partial sum in every order is then exact.
2. reachable-state DP: for each sub-multiset (count vector over the distinct terms), the set of (wsum, csum) some order reaches.
   Every order agrees iff the full multiset has exactly one state. The DP is capped at K3_P9_DP (200000) states, refused above that.
Otherwise the result is 'REFUSED p9-b fact order' and the query falls back. The tie check (equal strength, different TV, which fixes
the proof text order) now runs first.
The reviewer's kind of counterexample, terms (0.1,1),(0.7,1),(0.7,1),(0.9,1): it passes the old 4 orders, but other permutations
give different sums. Case b_permutation refuses it.
Cost: the py_acceptance s10_t2/s10_t3/s25_t3 ProbePaysOff folds (11 to 26 terms over 3 distinct (s, c)) and base_rate_cache (Q $x)
really are order-dependent, so they fall back now (-17 exact; coverage/COVERAGE.md).
s25_t3 #170-175: exact before only because the chainer's order matched the exporter's KB order. That match was never proven, so
these queries now fall back. Routing them again needs the chainer's child order modelled and proven (open, Phase 2B).

## Finding 2, (c) budget floor
budget_sweep.txt (bench/sc-cov/budget_sweep.sh + budget_cmp.py, the chainer at budgets 1..128 on the 6 P9 files vs the full
reference; '=' bit-exact, 'x' different answer = partial fold, '0' none). Partial folds ('x') occur up to budget 32. Every P9
query is full ('=') from 64 on (n <= 26). The exporter now routes a P9 side only if the query's literal budget >= max(100, 4n)
(K3_P9_BMIN, K3_P9_BPER). Otherwise it reports 'REFUSED p9-c budget' and the query falls back. A non-literal budget always
falls back.

## Forced fallback
p9_fallback_8of8.txt: pos bit-exact; a, b_fact_order, b_tie, c_size, b_permutation (new), c_budget (new, query 32), e. 8/8 PASS.
