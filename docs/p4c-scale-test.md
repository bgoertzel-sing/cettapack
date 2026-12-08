# P4C: does approximation pay on PLN? The 10x-w4 scale test, and hash-consing at export

Task t-2026-12-08-cettapack-sc-p4c-scale-test (revised plan, Phase 4 exit test 3; goal 2026-11-30-cettapack-pln-kernel).
Branch hive/t-2026-12-08-cettapack-sc-p4c-scale-test from cettapack main 5ebced9 (P4B merged as PR #42; no Supersedes line).
Evidence: evidence/p4c-2026-12-08/ (README.md: commands, builds, sanity-gate ledger). P4A's design (docs/p4a-w2-intervals.md)
and P4B's (docs/p4b-exporter-cycle.md) still hold; this document lists what P4C adds.

## 1. What changed

| order item | where | what |
|---|---|---|
| 1 hash-consing | bench/s1/kernel/export_kb3.py hashcons(), bench/sc1/cpx/cpx_exp.c hashcons() | default on (K3_HASHCONS=0 restores the old bytes): structurally identical nodes become one |
| 2 the family | bench/s1/gen_w4.py (unchanged), bench/sc1/cpx/cpx_exp.c CPX_SNAP_SHARE | 10x-w4 = gen_w4.py --paths 100; the C exporter could not export it (section 3), opt-in fix |
| 3 the two kernels | bench/sc1/p4c/pln_prune.c | the exact closure and the influence-pruned kernel, extended to And (product or Frechet enclosure), timed per query |
| 3 tables | bench/sc1/p4c/p4c_table.py | per query: exact value (oracle = pln_kernel4 --exact), served interval, measured error, certified bound, times |
| 4 replayer | bench/sc1/p4c/p4c_replay.py, p4c_seeds.py | exact-rational replay of every answer's certificate (on top of P3A/P4A's p3a_replay.py functions); 12 seeded bad certificates |
| all | bench/sc1/p4c/p4c_scale.sh, p4c_regress.sh | the scale test end to end; hash-consing regression over the p2c corpus |

Nothing on a served path changes except the export bytes (node numbering and count), and, on the opt-in P4A w2
interval contract only, the served intervals (8 become 6; q10 and q12 become exact points, because a shared node's
influence is now summed over its paths; every box still contains the oracle and the replayer accepts). pln_kernel4.c, the P4A interval
evaluator and the router are unchanged; CPX_SNAP_SHARE is off unless set.

## 2. Hash-consing at export (item 1)

**Rule.** After the export, nodes are visited in id order (children precede parents). Each node's children are replaced
by their canonical ids; two nodes are the same when they have the same op, the same printed constants, the same
canonical children in the same order, and the same map label (the full text). The first occurrence keeps the node and
is renumbered in order of first occurrence; query roots and the node ids inside 'cpu fold g1 .. gn = STMT' labels are
renamed. Both exporters implement it the same way and their output is byte-identical (section 2.2).

**Why values cannot change.** By induction over the order: a canonical node has the op, constants and (canonical)
children of every node it replaces, so the kernels compute the same double for it. A parent's child list maps
position by position to nodes with the same values, so folds (A, B, O, R, X, F) see the same values in the same order.
Duplicates inside one child list (two equal proofs under one X) keep their positions, so max-confidence ties resolve the
same way. Emptiness is a function of the same inputs. The rule does not look at the values: it is a structural identity.

**Key: full label, not the label prefix.** P4B's prototype (bench/sc1/p4b/p4b_hashcons.py) keyed on the label before
' = STMT' and kept the first label. That merges a node built as a node() result ('by r = S') with a structurally equal
source node ('by r'), and the map loses or gains the ' = S' annotation on some uses. The values are the same either way,
but the map is read by the proof renderer, the certificate registry (label classes) and the containment checker. I
chose the full label, so every map consumer sees exactly the labels it saw before. Cost: w2 goes from 2035 to 852 nodes
instead of 793.

### 2.1 Measurements

| | before (K3_HASHCONS=0) | after (default) |
|---|---|---|
| w2 nodes (s0_w2_wmtm, 1a image) | 2035 | 852 |
| w2 values (pln_kernel4 --exact, 14 roots), k3 values, proof text | | identical |
| w4 nodes | 3220 | 1610 (the repeated queries share their trees) |
| 10x-w4 nodes | 32200 | 16100; 200 answers bit-identical |
| p2c corpus, 96 exportable programs: nodes | 6785 | 3608 (45 programs change) |
| corpus k3 values, k4 exact values, proof_proto2 text | | identical on 96/96 (exporter/regress.tsv) |
| w2 interval certificate: certified nodes, interval answers | 452, 8 (P4B) | 334, 6 |
| w2 cold verification: interval replay, median of 3 (p4a_timing.sh, same chain) | 1044 ms | **671 ms** |
| w2 exact-contract replay | 96 ms | 65 ms |
| w2 oracle + emit + replay (interval) | 1151 ms | 761 ms |
| w2 C export (t_cc, in-process) | 474 ms | 495 ms |
| w2 warm, interval / exact contract (vs chainer b100, 19.0 s) | 23 / 15 ms (825x / 1265x) | 14 / 10 ms (1357x / 1900x) |
| pln_kernel4 --serve-iv (fresh process) | 12 ms | 7 ms |

The interval answers change from 8 to 6 because a shared node's influence is now the sum over all its paths, which
is the correct mass for the DAG it is (P4A's influence is per node). Before, the copies of one proof each carried part
of that mass and could each be pruned. Every interval still contains the oracle value (14/14, P4A_ORACLE_CHECK), and
the replayer accepts both certificates.

### 2.2 Python and C

bench/sc1/cpx/p2c_cmp.sh (97 corpus entries: 58 suite files, the 13 1a programs, w4, 51 fbx and 24 fbx9 programs;
this tree's exporters, both hash-consing): BYTE_EQ 96/97, as on main. The 97th, test_backward_open_query_results, fails
in both (Python exits 1 after 306 s; C aborts under the 4.5 GB cap), as on main. The first C version renamed the Q
line's k field along with the roots; p4c_regress.sh found it on four suite tests where w2 and w4 had not (k = 1 and
canonical id 1 coincide there), and the fix (ebe64a7) is what every number here was measured on.

## 3. The 10x-w4 family (item 2)

bench/s1/gen_w4.py --paths 100 (10x w4's 10 paths; depth 4, width 3, repeat 2, seed 20261201: the generator's
committed default, which feeds gen_workloads.py's seeded random.Random). Generator sha256 20b94ecea78f543a... (gen_w4.py)
and f78a857731bebb7f... (gen_workloads.py, unchanged). The family file has sha256 fb1a275c448a710f22dfd4ef9f82b2ad4662724a
5949272447d6b2d7ceb39af2 (72.3 MB, not committed: regenerate it), with 399200 compileadds (true 12100, noise 121000)
and 200 queries (100 targets, each asked twice). Export (C, CPX_SNAP_SHARE=1): 32200 nodes without hash-consing
(8000 A, 16200 L, 8000 M; one 161-node tree per query) or 16100 with it (the repeated queries share their trees); every
query has an answer, none empty. Canary through the same path: w4 (sha256 45a0711a..., as in S1) gives 20/20 answers
bit-equal to pln_kernel4 --exact and equal to S1's committed kernel2 answers (bit-exact to the chainer in S1).

**The exporter could not export it.** P2A's step 0 gives every query form its own snapshot of the KB at its position
(kb@q0, kb@q1, ...), with a full copy of the facts, and the ground loop grounds every snapshot. In a family whose
queries all follow the KB, that is one full copy and one full grounding per query, and the query scan then builds and
sorts the S-text of every atom per query, allocations that live until the export ends. Time and memory are quadratic in
the family size (bench/sc1/p4c/p4c_export_scaling.sh, cap 3 GB; scale/export_scaling.txt):

| paths (compileadds) | main's behaviour | CPX_SNAP_SHARE=1 | byte-identical |
|---|---|---|---|
| 10 = w4 (39920) | 3.0 s, 462 MB | 0.41 s, 68 MB | yes |
| 20 (79840) | 13.3 s, 1.76 GB | 0.96 s, 134 MB | yes |
| 40 (159680) | aborted at the 3 GB cap after 32 s | 2.7 s, 264 MB | - |
| 100 = 10x (399200) | aborted at the 3 GB cap after 3 s (uncapped: killed by my watchdog at 6.8 GB, still growing; the host had 3.9 GB free) | 11.6 s, 664 MB | - |
 CPX_SNAP_SHARE=1 (cpx_exp.c, opt-in) removes both quadratic terms: a snapshot taken
when nothing changed since the source's previous snapshot (same generation, prior confidence and drop count; every
other mutation of a KB bumps its generation) and with no Compute/FoldAll rule shares the previous snapshot's facts,
rules, base rates and grounding, and the S-sorted query pool is reused when the pool is the same. Neither shared
structure is mutated after creation (I checked every writer: shape() and implication queries copy into new KBs), so the
export is byte-identical: w4, 2x, and 97/97 p2c corpus programs (scale/snapshare_corpus.txt). Python has no counterpart (its w4 export takes minutes;
it would need the same change to export 10x).

## 4. Exact closure against the eps = 1e-3 pruned kernel (item 3)

**The exact kernel** is pln_kernel4's exact semantics (same tvf3.h formulas, fold orders and empty propagation),
evaluated from scratch for each query root; pln_prune --exact. Its answers are bit-identical to pln_kernel4 --exact (the
oracle, a separate binary) on all 200 queries.

**The pruned kernel** is P4A's influence-mass pruning (P4A doc 4.5-4.6) with three changes. (1) And (op A) is admitted:
its gain is 1 (both enclosures below are 1-Lipschitz in each input on [0, 1]). (2) It does not evaluate pruned
sub-DAGs: P4A's --iv evaluated the whole DAG exactly first, because it was a certificate producer, not a fast path.
(3) A one-pass test before the ladder: the influence of every node with no pruning (tau = 0). If no prunable node has
influence <= 1/2 (the largest ladder tau), no k prunes anything, because pruning only removes paths (a node's influence
can only fall) and the top-most pruned node keeps its full influence. The answer is then one exact evaluation. Otherwise
it runs P4A's ladder (binary search over k = 1..60, pruned interval evaluations).

**And over boxes.** The kernel's AndFormula strength is the independence product. product (the default) is the natural
interval extension of that product: it encloses the kernel's double whatever the correlation of the inputs' errors
(P4A Lemma 1: each occurrence is taken independently). Its width is <= the sum of the input widths for factors in [0, 1]
(telescoping), so the composition rule needs no second-order term, C = 0, and each A box adds (k-1) 2^-51 rounding slack.
frechet (P4C_AND=frechet, the order's "Frechet for And under unknown correlation") is [max(0, sum l_i - (k-1)), min h_i],
one ulp outward. It is the enclosure of a conjunction of events under unknown dependence. It is wider than the product
in general (it does not use the kernel's independence assumption), and its own excess enters E_s as iota(A) w_A, like
P4A's X hull excess. Confidence (both): prod_conf over boxes (the variance sum is increasing in every input),
conf_from_var by P4A's enclosure. Mass-based pruning stays behind P2H's nonnegative weight-domain guard (every PLN pack
is counting); pln_prune is not a served path and does not read the declaration.

**Why nothing can be pruned on this family.** Every leaf strength is 1.0 (BenchFact STV 1.0 c), every M node's branches
are P = (1.0, c), N = (0.0, 1.0) (8000 of 8000), and every A has 3 children. So every M has gain |1 - 0| = 1, every A
gain 1, every answer's sub-DAG is a tree (161 nodes), and every node's influence is the product of gains along its one
path: exactly 1. Pruning needs influence <= tau <= 1/2, so no node is pruned at any ladder k, for any eps. This is not
looseness of the bound: the root strength is the product of the 81 leaf strengths, its derivative with respect to any
one of them is the product of the other 80, which is 1, and replacing any internal node by [0, 1] makes the true range
of the root strength [0, 1]. No sound pruning that replaces a sub-DAG by an a-priori box can certify a strength width
below 1 here.

Per query: the median of R = 101 evaluations (memo reset between evaluations, not timed), 3 rounds, interleaved per
round; times are the sum over the 200 queries of the per-query medians. Host pop-os (8 cores, shared, load 3-4 during
the run: the acceptance chain was running), nice 19. scale/ledger.txt, scale/st/table_*.tsv.

| kernel | round 1 | round 2 | round 3 | per query (median, range) | vs exact |
|---|---|---|---|---|---|
| exact closure | 0.585 ms | 0.527 ms | 0.527 ms | 2.60 us (2.59-2.88) | 1 |
| pruned, eps = 1e-3, And = product | 1.330 ms | 1.246 ms | 1.243 ms | 6.25 us (6.06-6.59) | **0.42x** |
| pruned, eps = 1e-3, And = Frechet | 1.379 ms | 1.243 ms | 1.249 ms | 6.24 us (6.06-6.62) | **0.42x** |
| strength only (no confidence arithmetic) | 0.137 ms | 0.135 ms | 0.145 ms | | 3.9x (no certificate: c is unknown) |

| check, both And enclosures | result |
|---|---|
| answers / pruned answers | 200 / 0 (minimum influence over prunable nodes = 1 exactly in all 200) |
| certified strength bound E_s, confidence width | 0 and 0 on 200/200 (every answer is an exact point) |
| measured error against the oracle (pln_kernel4 --exact) | 0 on 200/200; the exact kernel and the pruned answers are bit-equal to the oracle |
| measured <= certified, certified <= 1e-3 | 200/200, 200/200 |
| certified/measured ratio | undefined (0/0) on every answer: nothing was approximated |

The pruned kernel is 2.4x slower than the exact one because it does the exact work plus one influence pass and the
sub-DAG ordering, and gets nothing back. End to end, both kernels sit behind the same 11 s export (section 7), so the
ratio of whole pipelines is 1.00 to four digits. The strength-only row is the cost floor of any scheme that skips the
confidence arithmetic. It is 3.9x faster than the exact closure, but it certifies nothing about the confidence (its
interval would be [0, 1]), so it is not an eps = 1e-3 answer.

**Soundness control on pruned answers** (the order's "useless if the bound is checked only on queries where pruning
removed nothing"). At eps = 1e-3 pruning removes nothing on every query, so the bound arithmetic is exercised by a
control: pln_prune --force D prunes every prunable node at distance >= D from the root (no budget) and certifies the
result with the same arithmetic. D = 2, 4, 6, product and Frechet, 200 answers each:

| control (200 answers each) | pruned nodes / box nodes per answer | contained | measured strength error | certified E_s | ratio E_s / measured | per-query time vs exact |
|---|---|---|---|---|---|---|
| D = 2, product / Frechet | 3 / 2 | 200/200 | 1 | 3.000000000000004 | 3 | 0.26x / 0.25x |
| D = 4, product / Frechet | 9 / 8 | 200/200 | 1 | 9.00000000000002 | 9 | 0.078x / 0.076x |
| D = 6, product / Frechet | 27 / 26 | 200/200 | 1 | 27.00000000000006 | 27 | 0.022x / 0.024x |

Every forced answer contains the exact value in strength and confidence. The root strength interval is [0, 1], which is
the true range (above), so the measured error is 1, and E_s (the sum of the pruned influences, plus slack) is 3, 9 or 27.
The ratio is the number of pruned siblings: influence is summed over pruned nodes, while their joint effect on the
product is clipped at 1. The confidence interval is [1e-6, 1] (measured error up to 0.986). The controls are also
slower than the exact kernel, and more so the more they prune: one box evaluation (the MP confidence over K = 32
strength pieces, outward rounded) costs about 300 point evaluations here, so pruning would have to remove more than
99% of a sub-DAG to break even before any 3x.

## 5. The replayer (item 4)

bench/sc1/p4c/p4c_replay.py: standard library only. It imports bench/sc1/cert/p3a_replay.py, the P3A/P4A replayer, for
its truth-value functions (written from tv_formulas.metta) and its exact-rational outward arithmetic, and adds And boxes,
the Frechet enclosure, the force-D rule and the k = 0 proof. Per answer, from the DAG and the certificate: (1) the
answer's sub-DAG, structural emptiness, support, and every influence in exact rationals; (2) the pruning rule: a k = 0
eps answer must have no prunable node of influence <= 1/2, k > 0 recomputes the pruned set at 2^-k and must prune
something, force-D recomputes 'distance >= D'; the certified live and pruned sets must equal the recomputed ones;
(3) certified influence >= recomputed, exact nodes bit for bit, every box recomputed outward and contained in the
certified one; (4) pruned mass: recomputed <= certified <= eps_s (eps answers); (5) the composed bound: certified E_s >=
mass + sum iota (w_excess + slack), the root's strength width <= E_s, and for eps answers E_s <= eps_s and the
confidence width <= eps_c.

| certificate set (200 answers each) | p4c_replay.py | ms |
|---|---|---|
| eps = 1e-3, product / Frechet | ACCEPT 200/200 / 200/200 (each answer's k = 0 proved: no prunable node of influence <= 1/2) | 1034 / 704 |
| force D = 2, product / Frechet | ACCEPT 200/200 / 200/200 | 2698 / 2689 |
| force D = 4, product / Frechet | ACCEPT 200/200 / 200/200 | 10468 / 9685 |
| force D = 6, product / Frechet | ACCEPT 200/200 / 200/200 | 30420 / 30960 |

So the bound arithmetic, the pruned mass (<= eps_s on the eps sets; recomputed <= certified everywhere) and the
containment were checked on 1600 answers, 1200 of them with pruned nodes. Seeded bad certificates (p4c_seeds.py, one
answer changed in each, from the eps and the D = 4 product sets): 12/12 rejected with the expected reason (k claimed
with nothing pruned, an exact value 1 ulp off, the root interval changed, mass over budget, E_s over eps, a node record
dropped, a box narrowed 1 ulp, mass understated, an influence understated, E_s understated, E_s below the root width, a
box node claimed pruned) and 2/2 nulls accepted.

## 6. Acceptance (order acceptance 4)

scripts/chain.sh on ebe64a7 (t_cc 5fc483b7, built from this tree; main 5ebced9's t_cc d5049c56 for flags off),
then a second suite run (scripts/rep2.sh), then the cost-gate A/B (scripts/ab.sh). logs/chain.log has every step.

| check | result |
|---|---|
| pilot | direct ACCEPT, forced bad certificate rejected |
| suite RUNS=3, rep1 | gates 120/120 EQ, VIOLATION 0, floor 1.14x, **served 54/91**, 0 served outside kernel-exact, routed 29 at 2.49x, all 40 at 1.89x, P2H 39/39, P3A 39/39 ACCEPT (checkd 78, CKD_TIMEOUT 0) |
| suite RUNS=3, rep2 | gates 120/120 EQ, VIOLATION 0, floor 1.25x, **served 53/91**, 0 served outside kernel-exact, routed 28 at 4.43x, all 40 at 1.87x, P2H 39/39, P3A 39/39 ACCEPT (checkd 78, CKD_TIMEOUT 0) |
| 1a RUNS=3 | gates 39/39 EQ, VIOLATION 0, floor 1.00x, 3.19x, FB 11/11, TV-EQ 14/14, proof 19/0, P3A 13/13 ACCEPT |
| flags off vs 5ebced9, maint (main's t_cc vs this tree's) | 5/5 SAME |
| flags off, same (this tree's t_cc both sides) | 5/5 SAME on every file and the cold output. The only log difference is EXPORTCMP on direct, machine_failure_inversion and existential_residual: main's accept_p2f.sh compares this tree's hash-consed C export with main's Python exporter (DIFF_DAG DIFF_MAP), and the tree's compares it with its own (EQ). That is the intended export change. |
| fixtures, joint | P2H fixtures, quantum 13/13, partial stream, joint, joint_bounds: pass |
| P4A w2 checks on the hash-consed DAG | interval and exact contracts ACCEPT, warm = cold, default = chainer b100 output, forced bad certificate rejected (IV_NOT_CONTAINED), oracle 14/14 both, seeds 34/34 rejected (33 with the expected reason; tau_lowered on q12 again MASS_UNDERSTATED, as in P4B) |

**Served below 55/91 in both runs.** No answer is wrong and no gate fails. The difference from P4B's 57 is the cost
gate's routing of files whose speedup is near 1: rep1 kept explicit_exists (#4, #14; median 1.055) and
negated_evidence_merge (#9; 1.093), and rep2 kept explicit_exists (1.035) and py_acceptance_s10_t2/t3 (#85; 1.047,
1.106) and routed negated_evidence_merge. These files flip between runs (P4B's own report noted explicit_exists
flipping between P4A and P4B). Hash-consing does not run on the warm path the gate times, and it only shrinks the DAG
the kernel reads. The A/B checks this directly on the two files rep1 kept, with hash-consing off and on, alternating:

| pair (order) | explicit_exists, off | explicit_exists, on | negated_evidence_merge, off | negated_evidence_merge, on |
|---|---|---|---|---|
| 1 (off, on) | KEEP, median 1.061 | KEEP, 1.006 | ROUTE, 1.181 | ROUTE, 1.161 |
| 2 (on, off) | KEEP, 1.074 | KEEP, 1.072 | ROUTE, 1.232 | ROUTE, 1.183 |

explicit_exists is kept with main's export as well, in both pairs. negated_evidence_merge is routed in all four. So the
two missing served ids of rep1 are not caused by hash-consing. On this host today explicit_exists measures about 1.06x,
at the gate's routing threshold; P4B's own rep1 routed it at 1.05x (an earlier version of this doc said 1.10-1.17x,
which was wrong). The served >= 55/91 line was not met in rep1 or rep2; the cause is the cost gate's measurement of
borderline files, which this change does not touch. (acceptance/costgate_ab.txt)

**Review 1: full-suite A/B.** One more RUNS=3 suite run per arm in one window, the same binaries, hash-consing off
(main's export) then on, under the bench lock at load 2.5-2.9 (scripts/rv1.sh, review1/):

| arm | gates | VIOLATION | floor | served | routed | all 40 | P2H / P3A |
|---|---|---|---|---|---|---|---|
| off (K3_HASHCONS=0) | 120/120 PASS | 0 | 1.16x | **55/91** | 30 at 2.58x | 1.96x | 39/39 / 39/39 ACCEPT |
| on (this branch) | 120/120 PASS | 0 | 1.12x | **55/91** | 30 at 2.52x | 1.91x | 39/39 / 39/39 ACCEPT |

Both arms kept the same 8 files, explicit_exists among them (1.095 off, 1.067 on). With the earlier runs, served is
54, 53, 55 with hash-consing on and 55 with it off: the line is met on the latest run, and it is sensitive to the
gate's decisions on files at about 1.05x.

## 7. The slowest step (item 5)

**In the scale test** the slowest step is the export, by four orders of magnitude: 11.1 s (10x, CPX_SNAP_SHARE=1)
against 0.53 ms for all 200 exact answers. Profile of the 10x export (gprof, scale/export_profile.txt): 51% is the
query scan, which matches every atom of the KB against each query's pattern (200 x 399k = 80M matches) and is still
quadratic in the family; 40% is grounding (two groundings: the base KB and the one shared snapshot). **Replacement,
proposed:** (1) look query candidates up in the ground index (the pattern's functor and constant arguments, the cands()
index the grounding already builds) instead of matching every atom; that removes the last quadratic term. (2) Let the
first snapshot share the base KB's grounding when nothing follows it (one grounding instead of two). (3) Make
CPX_SNAP_SHARE the default after review, and give export_kb3.py the same sharing so that the two exporters stay
comparable at this scale. Expected: 10x in about 3 s, linear. None of this changes an exported byte.

**On the served w2 path** (order item 1's measure): the cold verification's replay is still the slowest step after hash-consing: 671 ms,
against 495 ms for the export and 90 ms for oracle + emit. It is the exact-rational interval arithmetic (each box
node's MP confidence over K = 32 strength pieces, every operation a Fraction and two roundings). **Replacement,
proposed:** keep the outward arithmetic in floats. Compute RN(x op y) and step one ulp outward, which is sound because
RN is within half an ulp of the exact result. On top of that, P4A's 'store the accepted ladder index at
verification', so the replayer evaluates one tau instead of searching. The first makes replayed boxes up to 1 ulp wider
than the kernel's directed-rounding boxes, so the containment check would compare against the kernel's boxes widened
by the same ulp: a spec change, p4a-iv-2.

## 8. Verdict

**NO-GO.** On the 10x-w4 family the eps = 1e-3 pruned kernel is 0.42x the exact closure kernel (2.4x slower) with
either And enclosure, against the 3x needed. Every answer is exact: certified bound 0 <= 1e-3, measured error 0 on
200/200. The reason is structural, not a matter of tuning: the family's strengths are all exactly 1 and every gain is
1, so every node's influence is 1 and nothing is prunable at any budget below 1/2; where pruning is forced, the true
uncertainty is the whole interval. Two further facts from the measurements make a GO unlikely on PLN workloads of this
shape even where pruning would be possible. The exact closure is cheap (2.6 us a query, 161 nodes) next to the export
(55 ms a query at 10x). And a box evaluation costs about 300 point evaluations, so a pruned answer has to skip more than
99% of its sub-DAG to break even. By the plan's rule, Phase 4 closes with the w2 observation contract only, and
approximation on PLN is not pursued further.

## 9. Limits

- One family. Read the NO-GO as "for gen_w4's family shape", not for PLN at large: the 1e-3 bound is only ever
  certified where nothing was pruned, and the forced controls certify E_s = 3, 9, 27 on [0, 1] (sound but vacuous).
  The NO-GO comes from the w4 generator's constants (strength 1 everywhere, rule P.s = 1, N.s = 0). A
  family with strengths away from 1 and gains well below 1 (long chains of weak rules) would have prunable nodes, and
  this test says nothing about it, except that box evaluation is about 300x a point evaluation (above).
- The exact closure kernel here is pln_prune's port of pln_kernel4's evaluator (same tvf3.h). Its answers are bit-equal
  to pln_kernel4 --exact on all 200 queries. The served pln_kernel4 binary is not timed per query (it parses the DAG
  and answers every query in one process).
- Timings are per query, in process, medians of 101 evaluations, on a shared host under load 3-4 (the acceptance chain
  ran at the same time); 3 rounds agree within 10%.
- Frechet is implemented and replayed for strength only. Confidence is not a probability of an event, so it uses the
  same prod-conf enclosure in both modes.
- CPX_SNAP_SHARE exists in the C exporter only. The Python exporter cannot export the 10x family (it is quadratic in the
  same way and has no memory cap).
- The force-D controls are not a pruning rule anyone would serve. They exist to exercise the bound arithmetic, the
  replayer and the And enclosures on answers where pruning removed nodes.
