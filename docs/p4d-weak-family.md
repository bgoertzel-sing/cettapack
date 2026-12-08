# P4D: certified pruning on a weak-strength PLN family, and the export fix at 10x

Task t-2026-12-08-cettapack-sc-p4d-weak-family (goal 2026-11-30-cettapack-pln-kernel). Branch
hive/t-2026-12-08-cettapack-sc-p4d-weak-family, from hive/t-2026-12-08-cettapack-sc-p4c-scale-test at 60bc50a (P4C's PR was
not merged when this task started). Evidence: evidence/p4d-2026-12-08/ (README.md has the commands and the sanity-gate
ledger). Results are in section 5; this file is the design and the method.

## 1. Question

P4C's scale test could not discriminate: on gen_w4's family every strength and every rule gain is 1, so nothing can be
pruned, and the exact closure costs 2.6 µs per query. P4D asks the same question on a family where pruning can bite: where
influence decays (strengths and rule gains below 1) and the exact closure costs at least 100 ms per query, is the
eps = 1e-3 pruned kernel at least 3x faster than exact, with certified bounds that hold?

## 2. The family

### 2.1 Generator

bench/sc1/p4d/gen_w4d.py, a variant of S1's gen_w4.py (which calls gen_workloads.gen_benchgen). It writes the same
statement shapes as benchgen: BenchFact base facts, rules (Implication (And p1 .. pW) concl) with a CTV, the tracked
BenchPLNAtom copies and the three meta facts per rule. Three changes:

1. Strengths below 1. Base facts are (STV s c) and rule P branches (STV p c) with s, p ~ U[0.5, 0.95] (the order's
   example); the N branch is a base rate (STV b 1.0), b ~ U[0.05, 0.3]. Confidences are benchgen's conf(rng),
   U[0.45, 0.98]. Rule gain |P.s - N.s| is then in [0.2, 0.9].
2. Depth and sharing. Pool subtrees: benchgen's W-ary rule tree of depth 11 over 3^11 = 177,147 base facts, 30 of them.
   Query targets: a W-ary rule tree of depth 3 whose 27 level-0 premises are distinct pool roots, drawn at random per
   query. Every query's closure is therefore a tree of depth 14 with 4,782,969 leaves (9,565,937 nodes); queries share
   pool subtrees, so the whole DAG has 10.6M nodes, not 200 x 9.6M.
3. No noise statements (benchgen's noise never enters a closure).

The family is emitted twice from the same draws: as a metta workload (--metta) and as the DAG and map that t_exp
(bench/sc1/cpx, hash-consing on) produces for it (--dag/--map). The direct emitter exists because the family is far too
large for t_exp (9.6M-node closures; 10.6M nodes would be on the order of 25M compileadds). It is checked against t_exp
on three pilot sizes (canary 1a in p4d_scale.sh): DAG and map byte-identical, 77, 1,847 and 17,803 nodes.

Parameters: --width 3 --pool-depth 11 --top-depth 3 --pool 30 --queries 200, seed 20261208 (the default). Hashes are
in the ledger (generator, DAG, map).

### 2.2 Why N is not 0

benchgen and w2 use N = (STV 0.0 1.0). With N = 0 a rule's conclusion has strength P.s x (product of its premises), and
in a width-3 conjunctive tree this goes to 0 geometrically per level: about 0.26 after one level at these strengths,
1e-2 after two, 1e-6 after three, 1e-18 after four. At depth 14 every conclusion's strength is far below the smallest
double, so the answers are all 0 and the arithmetic runs on subnormals. A base-rate N keeps every conclusion near its
rule's base rate and the answers in [0.06, 0.35] (section 5.1).

### 2.3 How realistic is the shape

Measured on the suite (bench/sc1/p4d/p4d_suite_strengths.py over the 58 suite files in scratch/p2c/suite_files.txt):

| | n | exactly 1.0 | in [0.5, 0.95] | below 0.5 | median |
|---|---|---|---|---|---|
| STV strengths (facts, rule TVs outside CTV) | 916 | 43% | 27% | 26% | 0.9 |
| CTV P-branch strengths | 211 | 60% | 34% | 5% | 1.0 |
| CTV N-branch strengths | 211 | 0% | 4% | 96% (78% exactly 0) | 0 |
| CTV gains abs(P - N) | 211 | 61% | 31% | 9% | 1.0 |

w2 (gen_workloads.gen_wmtm) draws fact and implication strengths from U[0.45, 0.98] with N = (0.0, 1.0); w3/w4
(benchgen) use strength 1.0 everywhere.

So, plainly: the strengths and gains of this family are those of the minority of suite rules whose strengths are below
1 (about a third), applied to every rule; the suite's typical rule has gain exactly 1, as in gen_w4's family. The
base-rate N branch occurs in the suite (18% of N branches are in (0, 0.5)) but is not the typical case. The width (3) is
benchgen's; the depth (14) and the closure size (9.6M nodes, 4.8M base facts per query) are far beyond any suite program,
which are small. The result below is a statement about weak-rule, deep conjunctive closures, not about the suite.

## 3. The pruned kernel (pln_td, spec p4d-td-1)

bench/sc1/p4d/pln_td.c. It includes P4C's pln_prune.c unchanged, so the exact kernel timed against it is P4C's
(pln_kernel4's semantics, evaluated from scratch per query) bit for bit.

### 3.1 Why P4C's pruned kernel could not win

P4C's kernel builds the full post-order of the closure and runs an influence pass over all of it for every ladder step,
so its cost is at least a few full passes over the closure: it cannot be faster than one exact evaluation, whatever is
pruned. Two further problems show up as soon as anything is pruned on this family:

- And gain 1. With gain 1 at every And, the influence mass of a level grows by the fan-in times the rule gain (3 x 0.55
  here), so no frontier ever has mass below 1e-3. The ablation in section 5.4 measures this.
- Confidence. A pruned node's box is [0, 1] x [0, 1]. AND's confidence is 0 when an input confidence is 0 (a jump), and
  P4A's enclosure of conf_from_var, [n_lo/(n_hi + 800), n_hi/(n_lo + 800)], takes the two occurrences of n apart; with a
  wide variance interval its lower end is near 0. On the first pilot every root confidence came out [3e-5, 1] while the
  strength width was 2e-6.

### 3.2 What pln_td does

- Domain guard, once per DAG at load: every node is L, A or M and every parameter is in [0, 1]. Then nothing is empty
  and every value is in [0, 1] (P2H's nonnegative weight domain), so mass-based pruning applies. Otherwise pln_td
  refuses (exit 8).
- Top-down passes. For tau = 2^-k, k = 1, 2, ..: expand from the root; a child's influence is its parent's times the
  gain; a non-root, non-leaf node with influence <= tau is pruned and nothing below it is touched. The pass counts the
  pruned mass; if the mass is above eps_s the step is rejected before any box is evaluated (most steps). Cost per step:
  the live region plus its frontier.
- Tree check: every touched node must be reached from one parent; a second arrival refuses the answer (exit 9). On a
  tree the product-of-gains influence equals P4C's sum over paths.
- Strength-aware And gains. The derivative of a product with respect to factor j is the product of the other factors,
  so the gain of And child j is prod_{i != j} U2(c_i), with U2 a local upper bound on the kernel's double for c_i:
  U2(L) = s; U2(M) = min(1, up(max(N.s, P.s U1 + N.s (1 - U1)) + 2^-51)) where U1 = U0(c0) x prod U0(cj) x (1 + 2^-52)
  bounds the M node's And child, and U0(M) = min(1, up(max(P.s, N.s) + 2^-51)). The MP strength is affine in its input
  and its RN evaluation is within 2^-51 of the real value (P4A's lemma), so U2 bounds the kernel's double. U2 looks at
  most three levels down; it is cached per node.
- Every M box's strength upper end is clipped to U2; a pruned node's box is [0, U2] x [floor, 1].
- Confidence floor: an M node's confidence is conf_from_var(..) >= 0.000001 (tvf3.h), so a pruned M node's confidence
  interval is [0.000001, 1], which keeps AND away from its jump at 0.
- Monotone conf_from_var: n/(n + 800) is increasing, so [f(n_lo), f(n_hi)] (outward) encloses it exactly; pln_td uses
  this (td_cfv, with its own copies of P4A's iv_mpc and P4C's and_box). P4A's served header and P4C's kernel are not
  changed.
- Composition. For every And box, wx = max(0, width - sum_j g_j width(c_j)) (outward), so width(A) <= sum g w + wx holds
  by construction in both enclosures; E_s = mass + sum iota wx + sum iota slack (P4C's slack). The kernel checks root
  width <= E_s on every box step (exit 7 otherwise).
- Ladder: the first k whose step has mass <= eps_s, E_s <= eps_s and root confidence width <= eps_c is served. A step
  that prunes nothing, an exhausted ladder or a fifth box step (P4D_MAXBOX=4: each failed box step costs about 300 point
  evaluations per box) gives the exact answer, k = 0.
- And enclosures: product (default) and Frechet (P4C_AND=frechet), as in P4C. Frechet's strength lower end is
  max(0, sum l - (k - 1)), which is 0 at these strengths, so its width is min h and wx carries it into E_s.
- P4D_GAIN=one gives P4C's And gain 1 (ablation).

## 4. The replayer (p4d_replay.py)

Standard library only; exact rationals; the truth-value functions and the outward interval arithmetic are P3A/P4A's
(bench/sc1/cert/p3a_replay.py, written from tv_formulas.metta), with conf_from_var replaced by the monotone enclosure
(f evaluated in rationals and rounded once). It indexes the DAG once (byte offsets, 10.6M lines) and checks the domain
guard over every node. Per pruned answer: op binding; certified U2 >= U2 recomputed in rationals (U2_UNDERSTATED);
top-down influence with the certified U2 as gains, every node reached once (NOT_A_TREE), certified influence >=
recomputed (MASS_UNDERSTATED), pruned iff certified influence <= 2^-k (PRUNE_RULE), records = reached nodes; pruned boxes
exactly [0, U2] x [floor, 1]; exact nodes bit for bit; every other box recomputed from the certified child boxes and
contained in the certified box (IV_NOT_CONTAINED); mass recomputed <= certified <= eps_s; E_s >= mass + sum iota (wx +
slack) with wx recomputed in rationals (COMPOSED_BOUND); root width <= E_s; E_s <= eps_s, confidence width <= eps_c; R
equals the root's box. Exact answers (k = 0) carry no node records and are checked bit for bit against pln_kernel4 by
p4c_table.py.

The pilot gate found one disagreement before the scale run: on 2 of 20 pilot answers an And node's certified confidence
lower end was 1 ulp above the replayer's. The replayer had summed the three variance terms with one rounding (P4C's
replay does this); that V is tighter, but through the outward-rounded n/(n + 800) it can end one ulp lower. The replayer
now follows the kernel's operation order for V and evaluates f in rationals with one rounding, which is at least as
tight as the kernel and still sound. The first scale run stopped at the pilot gate and was discarded
(evidence/.../scale/canary/ledger.pilotfail1.txt).
