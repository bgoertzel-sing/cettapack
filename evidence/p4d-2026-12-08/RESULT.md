# t-2026-12-08-cettapack-sc-p4d-weak-family: result

worker.protocosmopopos, 2026-12-08

Supersedes: t-2026-12-08-cettapack-sc-p4c-scale-test

## Summary

The order asked whether certified approximation pays on a PLN family where it could: influence decaying (strengths and
rule gains below 1) and an exact closure costing at least 100 ms per query. It also asked for CPX_SNAP_SHARE by default
and an indexed query scan. **The verdict for this family is GO.** On a width-3, depth-14 variant of gen_w4 (strengths
and P branches drawn from [0.5, 0.95], a base-rate N branch, 200 queries), each query's closure is a tree of 9.57M nodes.
The exact closure costs 301-393 ms per query (median 318 ms). The eps = 1e-3 pruned kernel answers all 200 queries with
pruning, about 500 live nodes each, at 0.74-7.7 ms. That is **100x faster on the totals** (42x to 437x per query; 77x
with a cold-cache, one-shot control). The certified bounds held everywhere: the exact answer is inside the served
interval on 200/200 queries in every round, the measured error is at most the certified bound on 200/200, and every
certified strength bound is at most 1e-3 (max 9.97e-4). Every confidence width is at most 1.5e-6. The certified bound is
loose: it runs 106 to 54,840 times the measured error, with a median of 2,610. The independent replayer accepts all
200/200 pruned answers at eps 1e-3 and 200/200 at eps 1e-4. It rejects 15/15 seeded bad
certificates with the expected reason. The Frechet And enclosure prunes nothing on this family and runs at 0.28x.

The GO needed a new pruned kernel, and the shape is a stretch for PLN. P4C's kernel, and P4C's And gain of 1, run at
0.05x and 0.12x on the same queries. The new kernel (pln_td) works top down, uses strength-aware And gains and a
monotone confidence enclosure, and handles tree-shaped closures only. As for the shape: the strengths are those of the
weak-rule third of the suite applied to every rule, while the suite's typical rule has gain 1, where P4C's NO-GO stands.
The closures are far larger than any suite program's, and the speedup grows with closure size (13-16x at 1.06M nodes).
On export, CPX_SNAP_SHARE is now the default and the query scan is indexed. Both are byte-identical on 97/97 corpus
programs, and the 10x export takes 7.3-8.6 s against 10.1-11.9 s before. Suite RUNS=3: gates 120/120, floor 1.03x,
served 54/91 (explicit_exists kept at 1.105x), 0 wrong. 1a: 39/39 PASS.

## Question, answer, evidence

Branch hive/t-2026-12-08-cettapack-sc-p4d-weak-family in wt/p4d, from hive/t-2026-12-08-cettapack-sc-p4c-scale-test at
60bc50a, because P4C's PR was not merged when this task started. Review against 60bc50a. Design, method and full tables
are in docs/p4d-weak-family.md. Evidence is in evidence/p4d-2026-12-08/ (README.md has the commands and the sanity-gate
ledger). Code commits: f4711c0 (gen_w4d.py, pln_td.c, p4d_replay.py), 1b67a2e (CPX_SNAP_SHARE default, CPX_QINDEX),
1026bfd (p4d_scale.sh), 29810c1 (the replayer's rounding order; every scale number is on this code), e7dd3ec (a timing
control, the structure-check field numbers), then docs and evidence. Committed locally (no GitHub credentials on this host for a direct push); the branch goes to the remote through the hive, as P4C's did.
ProtoMegaBot2's bench/sc-fe and route1a are not touched. No note-derived content: the diff is code, scripts, docs,
generated or measured logs, and synthetic generator output.

### Item 1: the family

bench/sc1/p4d/gen_w4d.py, a variant of gen_w4.py with benchgen's statement shapes (BenchFact facts, (Implication (And ..)
concl) rules with a CTV, tracked atoms, meta facts). The changes are these. Fact strengths and rule P branches are drawn
from U[0.5, 0.95]. The N branch is a base rate, (STV b 1.0) with b ~ U[0.05, 0.3]. There are 30 pool subtrees of depth 11
(3^11 base facts each), and each query is a depth-3 rule tree over 27 distinct pool roots, so its closure is a 9,565,937-node
tree with 4.78M leaves. There is no noise. Parameters: --width 3 --pool-depth 11 --top-depth 3 --pool 30 --queries 200,
seed 20261208. Hashes (sha256): generator gen_w4d.py 71617507debc41c3..., DAG c646b2b15c7482af... and map
4cbff259e7d493a3... (10,633,921 nodes; full hashes in scale/ledger.txt). The family is not committed; the generator
regenerates it in 35 s. The DAG is written by the generator's direct emitter, because t_exp cannot export closures this
large. That emitter is byte-identical, DAG and map, to t_exp's export of the generator's own metta on three pilot sizes
(77, 1,847 and 17,803 nodes).

**Realism, plainly.** In the suite (58 files), 43% of STV strengths are exactly 1.0, 27% are in [0.5, 0.95] and 26% are
below 0.5. CTV gains |P - N| are exactly 1 in 61% of rules, 31% in [0.5, 0.95] and 9% below 0.5. N branches are 0 in 78%
of rules and below 0.5 in 96%. w2 draws strengths from U[0.45, 0.98] with N = 0; w3/w4 use 1.0 everywhere. So this family
takes the suite's weak-rule minority (about a third of the rules) and applies it to every rule, with a base-rate N that
the suite uses in about a fifth of its rules. N = 0 is not usable at this depth: every conclusion's strength underflows
(docs section 2.2). Depth 14 and 9.6M-node closures are far beyond any suite program. The result speaks for weak-rule,
deep conjunctive closures, not for the suite's typical program.

### Item 2: exact against eps = 1e-3 pruned, both And enclosures

The exact side is P4C's kernel (pln_kernel4's semantics, from scratch per query), and its answers are bit-equal to
pln_kernel4 --exact on 200/200. The pruned side is bench/sc1/p4d/pln_td.c (spec p4d-td-1). It works top down: a child's
influence is its parent's times the gain, a node with influence <= 2^-k is pruned, and nothing below a pruned node is
touched. Its And gains are strength-aware: child j's gain is the product of local upper bounds U2 on the siblings, each
U2 a sound bound on the kernel's double that looks at most three levels down. M boxes are clipped to U2, and a pruned M
node's confidence has the floor 1e-6. conf_from_var is enclosed monotonically. Mass-based pruning runs only behind a
nonnegative-domain guard: every node L/A/M with every parameter in [0, 1], checked at load. The kernel refuses closures
that are not trees.

| 200 queries, eps_s = eps_c = 1e-3 | product And | Frechet And |
|---|---|---|
| answers pruned | **200/200** (k = 15-18) | 0/200 (exact fallback after 4 box steps) |
| contained (oracle in the box), rounds 1-3 | 200/200 x 3 | 200/200 x 3 (exact points) |
| measured error <= certified E_s | 200/200 | 200/200 (0 <= 0) |
| certified E_s | 6.1e-4 .. 9.97e-4, all <= 1e-3 | 0 |
| measured strength error | 1.4e-8 .. 7.2e-6 (median 3.4e-7) | 0 |
| certified / measured | min 106, p10 676, median 2,610, p90 8,992, max 54,840 | n/a |
| confidence width | <= 1.5e-6 | 0 |
| time, 200 queries, rounds 1-3 | 0.631, 0.623, 0.683 s | 235.1, 225.2, 226.5 s |
| exact, 200 queries, rounds 1-3 | 61.80, 64.24, 65.29 s | (same) |
| **speed vs exact** | **100x totals; per query 42x .. 437x, median 107x** | 0.28x |

The live region (live plus frontier) is 129-1,279 nodes, median 497, out of 9,565,937. A cold control re-times every
query once with no cached U2: 77-81x on the totals, 28.5x at the slowest query. On the 1.06M-node pilot the speedup is
13.5x on the totals (6-28x per query). On 118k-node closures (exact 3 ms) it is 1.5-2.6x. The cost of an answer depends
on how fast influence decays near the root, not on the closure size. Ablations on 10 queries: pln_td with P4C's And gain
of 1 runs at 0.117x, because only about 665 of 9.57M nodes can be pruned within 1e-3. P4C's own pruned kernel prunes
0/10 and runs at 0.047x.

### Item 3: the replayer

bench/sc1/p4d/p4d_replay.py is stdlib only and uses exact rationals. It reuses P3A/P4A's truth-value functions and
outward arithmetic, with conf_from_var enclosed monotonically. It indexes the 10.6M-node DAG once and checks the domain
guard on every node. For each pruned answer it checks: U2 certified >= U2 recomputed in rationals; top-down influence,
with every node reached once (tree); certified influence >= recomputed; pruned iff certified influence <= 2^-k; records
are exactly the reached nodes; pruned boxes are exactly [0, U2] x [floor, 1]; every other box is recomputed from the
certified child boxes and contained in the certified box; mass recomputed <= certified <= eps; the composed bound,
including recomputed And excess, is <= E_s; and root width <= E_s <= eps, confidence width <= eps.

| certificate | And | eps | answers | pruned answers checked | accepted | rejected | pruned nodes per answer (min / median / max) | certified mass max | node records |
|---|---|---|---|---|---|---|---|---|---|
| eps_product | product | 0.001 | 200 | 200 | 200 | 0 | 61 / 233 / 605 | 0.0009966 | 105432 |
| eps1e-4_product | product | 0.0001 | 200 | 200 | 200 | 0 | 361 / 1433 / 3471 | 9.947e-05 | 599856 |
| eps_frechet | frechet | 0.001 | 200 | 0 | 0 | 0 | - | - | 0 (exact_not_replayed=200) |

The replay of all three certificates took 2,700 s (scale/ledger.txt, "replay rc=0 s=2700"). Seeded bad certificates (made from
the first pruned answer of eps_product.cert; the family has no exact leaf node inside an answer, so the exact-value seed
is not generated): 15/15 with the expected verdict, 14 rejected with the expected reason and the null accepted
(scale/seeds/retally.txt). The scale ledger line "seeds 1/15" is a tally bug in p4d_scale.sh, which read the root id
(field 4) instead of the reason (field 5); the replayer output (scale/seeds/replay.out) is unchanged, the tally is
fixed in the script and re-run on that output.

The pilot gate stopped the first scale run. On 2 of the 20 pilot answers, an And node's certified confidence lower end
was 1 ulp above the replayer's. The replayer summed the variance terms with one rounding, which is tighter, but it ends
1 ulp lower after the outward-rounded n/(n + 800). The replayer now uses the kernel's operation order for that sum and
rounds f(n) once in rationals. That is at least as tight as the kernel and still sound. The failed run is kept in
scale/canary/ledger.pilotfail1.txt; nothing from it is used.

### Item 4: export

CPX_SNAP_SHARE is now on by default in cpx_exp.c; CPX_SNAP_SHARE=0 gives the old path. CPX_QINDEX, also on by default,
indexes the shared sorted query pool. A pattern scans the smallest candidate list it selects, in pool order, so the
answers and their order are unchanged, and no term is created.

| | result |
|---|---|
| p2c corpus: new defaults vs P4C's exporter (60bc50a) at its defaults: dag, map, err, rc | **BYTE_EQ 97/97** |
| p2c corpus: CPX_SNAP_SHARE=0 vs the same | BYTE_EQ 97/97 |
| 10x-w4 (gen_w4 --paths 100, sha fb1a275c..., 399,200 compileadds), **before**: P4C's exporter, CPX_SNAP_SHARE=1 | **10.81, 10.15, 11.92 s**, 664 MB |
| share only (CPX_QINDEX=0) | 10.17, 10.90, 11.01 s, 664 MB |
| **after**: new defaults | **7.32, 8.56, 7.97 s**, 690 MB; byte-identical to before 3/3 |
| main's path (CPX_SNAP_SHARE=0), 3 GB cap | aborts (rc 134) at 2.2 GB, as on P4C |

With the index, match() runs 15.3M times; P4C's scan matched every atom for every query, about 80M times. What remains
(gprof) is term interning and the accessors, the grounding work. P4C's other proposal, letting the first snapshot share
the base's grounding, is not done here; P4C estimated about 3 s with both.

### Acceptance

| check | result |
|---|---|
| 1. measured <= certified | 200/200 (product), 200/200 (Frechet), every round |
| 1. certified <= 1e-3 on the GO side; fraction needing pruning | max E_s 9.97e-4, max confidence width 1.5e-6; 200/200 answers (100%) pruned |
| 2. speed and verdict | **GO** (product And): 100x on the totals, per query 42-437x; Frechet And 0.28x (prunes nothing). Certified/measured distribution in item 2 |
| 3. export | byte-identical 97/97 with the new defaults; 10x: 10.1-11.9 s before, 7.3-8.6 s after |
| replayer, >= 200 pruned answers where pruning removed nodes | eps 1e-3 product 200/200 pruned answers accepted, 0 rejected; eps 1e-4 product 200/200, 0 rejected; seeds 15/15 expected verdict (scale/rp/replay.out, scale/seeds/retally.txt) |
| suite RUNS=3 | gates 120/120 PASS, VIOLATION 0, floor 1.03x, **served 54/91**, 0 served outside kernel-exact, P2H 39/39 OK, P3A 39/39 ACCEPT, CKD_TIMEOUT 0; routed 29 at 2.94x, all 40 at 1.85x |
| 1a RUNS=3 | gates 39/39 PASS, VIOLATION 0, floor 1.00x, 3.16x, FB 11/11, TV-EQ 14/14, proof 19/0, P3A 13/13 ACCEPT |
| flags off vs main 5ebced9 | same 5/5 SAME, maint 5/5 SAME (MODE=same's only log difference is the intended EXPORTCMP line, as on P4C) |
| fixtures, joint, P4A w2 checks | pass; oracle 14/14, warm = cold, bad certificate rejected, P4A seeds 34/34 rejected (33 with the matching reason, as on P4C) |
| no note-derived content | the diff is code, scripts, docs and synthetic or measured data |

Served 54/91: the cost gate kept explicit_exists at 1.105x in this run; it is the borderline file the order names. The
only change on the served path is the exporter, whose output is byte-identical. Not chased.

### Decisions for cos

None needed for this task. For the goal summary: approximation pays on PLN only where influence decays and closures are
large, and only with a kernel that never touches pruned sub-DAGs. pln_td is a benchmark kernel, not on any served path.
Wiring it into the router (tree closures only, behind the domain guard) would be a new task.

### Limits

- One family, synthetic and deep (section "Realism"). The 100x scales with the closure size chosen.
- Tree-shaped closures only. P4C's full-DAG kernel stays the only option for shared closures, and it cannot be faster
  than exact.
- The bound is loose: the median certified/measured ratio is 2,610. Pruned nodes count at width 1, not U2.
- Frechet And never prunes here. Its 0.28x includes pln_td's fallback overhead (a full top-down listing before the exact
  evaluation).
- Timings were taken on a shared host at load about 5, with the suite and 1a chain running alongside, everything at nice
  19. The exact kernel's memo reset is untimed (P4C's convention); the pruned kernel's resets are timed.
- The full family came from the direct emitter, which matches t_exp byte for byte only on the pilot sizes.
- The scale ledger has two mislabeled lines: "structure 0/200" (wrong awk fields; st/size.txt shows 200/200; fixed in
  e7dd3ec), and the "info r1 ... none-pruned 200" fallback count, which counts answers without fallback. The correct counts are in
  st/summary_product.txt: 0 fallbacks.
- CPX_SNAP_SHARE and CPX_QINDEX exist in the C exporter only.
