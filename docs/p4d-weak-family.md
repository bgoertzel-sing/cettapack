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

## 5. Results

All numbers from scale/ledger.txt (p4d_scale.sh at 29810c1; binaries pln_td 0dc51d90, pln_kernel4 755a16e6) and the
tables in scale/st; distributions by p4d_summary.py (scale/st/summary_*.txt). Host load 4.8-5.0 during the timing rounds
(the suite/1a chain ran alongside; every job at nice 19).

### 5.1 The family

N = 10,633,921 nodes (5,314,410 L, 2,659,790 M, 2,659,721 A), 200 queries. Structure check (pln_td --size): 200/200
closures are trees of 9,565,937 nodes (4,782,969 L, 2,391,484 M, 2,391,484 A). (The ledger's structure line says 0/200:
its awk used the wrong field numbers; st/size.txt has 200/200, and the script is fixed in e7dd3ec.) Parameters as drawn:
leaf s in [0.5, 0.95], mean 0.725; P.s in [0.5, 0.95]; N.s in [0.05, 0.3]; gain P.s - N.s in [0.20, 0.90], mean 0.550.
Oracle (pln_kernel4 --exact): 200 answers, none empty; root strength 0.053-0.308 (median 0.174), confidence
0.99949-0.9999.

### 5.2 Exact against eps = 1e-3 pruned (product And)

| | value |
|---|---|
| exact closure per query (P4C's kernel, from scratch), median of 3 per query | 301-393 ms, median 318 ms |
| exact, 200 queries, rounds 1-3 | 61.80 s, 64.24 s, 65.29 s |
| pruned, 200 queries, rounds 1-3 (median of 5 per query) | 0.631 s, 0.623 s, 0.683 s |
| speed of totals (median rounds) | **100x** (101.8x by p4c_table's median-round rule) |
| speed per query | min 41.8x, p10 55x, median 107x, p90 199x, max 437x |
| answers pruned | 200/200 (100%); k = 15-18 (tau = 2^-15 .. 2^-18) |
| live + frontier nodes per answer | 129-1,279, median 497 (of 9,565,937) |
| pruned nodes per answer | 61-605, median 233 |
| contained (oracle inside the served box) | 200/200, every round |
| measured error <= certified E_s | 200/200 |
| certified E_s | 6.1e-4 .. 9.97e-4 (all <= 1e-3) |
| measured strength error | 1.4e-8 .. 7.2e-6, median 3.4e-7 |
| certified / measured (strength) | min 106, p10 676, median 2,610, p90 8,992, max 54,840 |
| confidence width | 2.3e-12 .. 1.5e-6 (all <= 1e-3) |
| exact kernel bits = pln_kernel4 | 200/200 |

Cold control (scale/st/cold_ledger.txt, binary from e7dd3ec, same code path): one timed answer per query with every U2
recomputed (P4D_U2_NOCACHE=1): 0.806 s for 200 queries, 77-81x against the three exact rounds, per query 28.5x minimum.

### 5.3 Frechet And

0/200 answers pruned. Frechet's strength lower end, max(0, sum l - (k - 1)), is 0 for every And here (three strengths
around 0.2-0.4), so its width is min h, which the gain-weighted sum of the inputs' widths does not cover; wx carries the
difference into E_s and no ladder step meets 1e-3. Every answer took four box steps and then the box-step cap's exact
fallback: 1.07-1.43 s per query, 0.28x exact (224-235 s per round). The fallback in pln_td also lists the whole closure
top-down before evaluating, so 0.28x overstates the loss against a plain exact evaluation; the verdict does not depend on
it: Frechet never answers below exact cost on this family. All 200 answers are exact points, bit-equal to the oracle.

### 5.4 Ablations (first 10 queries)

| kernel | answers pruned | live nodes | speed vs exact |
|---|---|---|---|
| pln_td with P4C's And gain 1 (P4D_GAIN=one) | 10/10 at k > 0, but only about 665 of 9,565,937 nodes removed | 9,565,272 | 0.117x |
| P4C's pruned kernel (pln_prune, full-DAG passes, gain 1) | 0/10 | (whole closure) | 0.047x |

With gain 1 at every And, influence does not decay with depth (fan-in 3 x mean rule gain 0.55 > 1 per level), so only a
handful of nodes can be pruned within 1e-3 and the answer costs a full box evaluation. The strength-aware gain is what
makes the family prunable; the top-down kernel is what turns pruning into speed.

## 6. Export: CPX_SNAP_SHARE by default, and the indexed query scan

bench/sc1/cpx/cpx_exp.c. P4C's CPX_SNAP_SHARE (a snapshot taken when nothing changed since the source's previous
snapshot shares that snapshot's facts, rules, base rates and grounding, and the S-sorted query pool is reused) is now on
unless CPX_SNAP_SHARE is set to something other than 1. New: CPX_QINDEX (default on, needs the shared pool), an index
over the sorted query pool, built once per pool: (head symbol, arity) -> positions, and (constant, list, argument
position) -> positions, each list in ascending pool order. A query pattern with a symbol head scans the smallest list it
selects instead of every atom; the list is a superset of the matches in the same sorted order, so the answers and their
order are the full scan's. No term is created by the index (keys are term ids), so term numbering, and every printed
byte, is unchanged. The Python exporter (export_kb3.py) has neither; it cannot export the 10x family.

| check | result |
|---|---|
| p2c corpus, new defaults vs P4C 60bc50a's exporter with its defaults (dag, map, err, rc) | BYTE_EQ 97/97 |
| p2c corpus, CPX_SNAP_SHARE=0 vs P4C 60bc50a's defaults | BYTE_EQ 97/97 |
| 10x-w4 (gen_w4.py --paths 100, sha256 fb1a275c..., 399,200 compileadds), before vs after, 3 rounds | byte-identical 3/3 (and share-only 3/3) |

10x export time and peak memory (export/ledger.txt; nice 19, load 2.9-3.6; each round runs before, share only, after,
in that order):

| | round 1 | round 2 | round 3 | peak RSS |
|---|---|---|---|---|
| before: P4C's exporter, CPX_SNAP_SHARE=1 (P4C's opt-in) | 10.81 s | 10.15 s | 11.92 s | 664 MB |
| share only (this tree, CPX_QINDEX=0) | 10.17 s | 10.90 s | 11.01 s | 664 MB |
| after: this tree's defaults (share + index) | 7.32 s | 8.56 s | 7.97 s | 690 MB |
| main's path (CPX_SNAP_SHARE=0), 3 GB cap | aborts (rc 134) at 2.2 GB after 3.4 s | | | |

With the index, match() is called 15.3M times in the whole export (P4C's profile attributed 51% of the time to the
scan, one match per atom per query: about 80M). What is left (export/export_profile_after.txt, gprof of the new default)
is spread over term interning and the term accessors: intern 17%, cpx_is_tup 17%, cpx_at 16%, imap_get 10%, match 3%. P4C's other proposal, letting the first snapshot
share the base KB's grounding, would remove one of the two groundings; it is not done here. Expected about 3 s in P4C's
estimate; measured 7.3-8.6 s with the index alone.

## 7. Acceptance chain (suite and 1a)

scripts/chain.sh (P4C's chain with this task's paths, without P4C's hash-consing-off timing), at e7dd3ec, binaries t_cc
224ebbe4 (this tree's cpx_exp.c), main 5ebced9's t_cc d5049c56, pln_kernel4 755a16e6, t_cert 1dd658e3, cetta 40a16c29.
It ran alongside the scale run (load 4.2-5.5, every job at nice 19).

| check | result |
|---|---|
| pilot (direct ACCEPT, forced bad certificate rejected) | 1 / 1 |
| suite RUNS=3 (40 files) | gates 120/120 PASS, VIOLATION 0, floor 1.03x, **served 54/91**, 0 served outside kernel-exact, P2H verify 39/39, P3A 39/39 ACCEPT and 0 rejects, CKD_TIMEOUT 0; routed 29 files at 2.94x, all 40 at 1.85x |
| suite cost-gate KEEPs (9) | best_first_runtime 0.952, evidence_semantics 1.056, explicit_exists 1.105, forward_backward_compose 1.089, implication_premise 0.881, member_compat 0.933, negated_facts 1.003, numeric_pattern_dist 0.883, py_acceptance_s10_t2 0.975 |
| 1a RUNS=3 (13 workloads) | gates 39/39 PASS, VIOLATION 0, floor 1.00x (cost-kept files run the chainer), 3.16x on the sum of medians, FB gate 11/11, TV-EQ 14/14, proof check 19 match / 0 miss, P3A 13 ACCEPT, CKD_TIMEOUT 0 |
| flags off vs main 5ebced9, MODE=same and MODE=maint | 5/5 SAME and 5/5 SAME; MODE=same's only log difference is the intended EXPORTCMP line (main's Python exporter vs this tree's hash-consed C export), as on P4C |
| fixtures | P2H contract/merge/scope PASS, quantum 13/13, partial-stream PASS, joint_bounds and joint unit tests pass |
| P4A w2 checks | cold+verify ACCEPT (interval and exact contracts), warm = cold, default path SAME as the plain b100 output, forced bad certificate rejected, oracle 14/14 contained, 6 intervals, P4A seeds 34 rejected (33 with the matching reason, as on P4C and P4B), nulls 2/2 |

Served 54/91: explicit_exists is kept by the cost gate at 1.105x this run (median of its rounds); it is the borderline file
the order names, and nothing in this change touches the served path except the exporter, whose output is byte-identical.
The 55/91 is not chased.

## 8. Limits

- One family, synthetic, and deliberately deep: 9.6M-node closures and 4.8M base facts per query are far beyond any suite
  program. Its strengths are those of the suite's weak-rule minority applied everywhere; the suite's typical rule has gain
  exactly 1, where P4C's NO-GO stands. The base-rate N branch is a departure from benchgen and w2 (section 2.2).
- The speed comes from the live region (about 500 nodes) being independent of the closure size: pruned cost depends on
  how fast influence decays near the root, exact cost on the closure. The 100x is therefore a function of the closure size
  chosen (about 30 ms exact and 13-16x on the 1.06M-node pilot; 2.6 ms and 1.5-2.6x on 118k-node closures).
- Tree-shaped closures only: pln_td refuses a closure with a shared node (exit 9; canary 1c). P4C's full-DAG kernel
  remains the only pruned kernel for shared closures, and it cannot be faster than exact (section 3.1).
- The certified bound is loose: E_s is 106-54,840 times the measured error (median 2,610), because the mass counts every
  pruned node at width 1 while its box is [0, U2] and the true sensitivity is far below the gain bound. A tighter mass
  (width U2) would prune more; not done.
- Frechet And never prunes here (section 5.3).
- pln_td's static data: the domain guard is checked once per DAG at load; U2 is cached per node (a local function of the
  node and three levels below it); the cold control recomputes it per answer and changes little (5.2).
- Timings are in-process medians on a shared host at load about 5; the exact kernel's memo reset is untimed (P4C's
  convention); the pruned kernel's resets are timed.
- The direct DAG emitter, not t_exp, produced the scale family; it is byte-identical to t_exp on three pilot sizes up to
  17,803 nodes, not on the full family (which t_exp cannot export).
- CPX_SNAP_SHARE and CPX_QINDEX exist in the C exporter only.
