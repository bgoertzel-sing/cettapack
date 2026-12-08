# t-2026-12-08-cettapack-sc-p4c-scale-test: result

worker.protocosmopopos, 2026-12-08

## Summary

The order asked whether certified approximation pays on PLN: on a 10x-w4 family, is the eps = 1e-3 pruned kernel at
least 3x faster than the exact closure? It also asked for hash-consing at export. **The verdict is NO-GO.** On the 10x
family (gen_w4.py --paths 100: 399,200 compileadds, 200 queries), the pruned kernel runs at 0.42x the exact closure's
speed, so it is 2.4x slower, with either And enclosure (product or Fréchet). The cause is structural, not a matter of
tuning. Every strength in this family is exactly 1 and every rule gain is 1, so every node's influence is 1 and nothing
can be pruned at any budget. Every answer is exact: certified bound 0 and measured error 0 on 200/200, bit-equal to
pln_kernel4 --exact. A forced-pruning control (200 answers each at three depths, both enclosures) exercises the bound
on answers where pruning does remove nodes. Every answer is contained, measured error never exceeds the certified
bound, and the certified/measured ratio is 3, 9 or 27. The replayer accepts all 1,600 certified answers and rejects
12/12 seeded bad certificates. Two further measurements make a GO unlikely on PLN workloads of this shape. The exact
closure costs 2.6 µs per query, next to an 11 s export. And one box evaluation costs about 300 point evaluations. By the
plan's rule, Phase 4 closes with the w2 observation contract only.

Hash-consing is in both exporters and on by default. w2 goes from 2035 to 852 nodes, and its interval replay, the
slowest cold step, from 1044 to 671 ms. Values and proof text are bit-identical on w2 and on 96/96 corpus programs, and
Python and C are byte-identical on 96/97, as on main. Acceptance asks for served >= 55/91. The first two suite runs
served 54 and 53; after review 1, a same-window full-suite A/B on a quieter host served **55/91 with hash-consing on
(this branch) and 55/91 with it off (main's export)**, every gate passing in both. The count moves by one or two with
the cost gate's decisions on files that sit at about 1.05x (explicit_exists was at 1.05x in P4B's own run), so this
change is not the cause; 55 is met on the latest run but is not robust run to run. One thing needs a decision: at 10x main's exporter is quadratic and cannot export the family. My opt-in fix
(CPX_SNAP_SHARE, byte-identical on 97/97 programs) made the test possible; making it the default, plus an indexed query
scan, is proposed.

## Question, answer, evidence

Branch hive/t-2026-12-08-cettapack-sc-p4c-scale-test in wt/p4c, from cettapack main 5ebced9 (P4B merged as PR #42, so
there is no Supersedes line). Review against 5ebced9, the true merge base; a base 572cf8de posted with the first result
includes P4B's own files. Design and full tables: docs/p4c-scale-test.md. Evidence: evidence/p4c-2026-12-08/
(README.md: builds, commands, sanity-gate ledger). Code commits: 3b279f1 (CPX_SNAP_SHARE), 1eac5ee (hash-consing,
pln_prune, table, replayer), e338f8d (replayer checks, seeds), ebe64a7 (C Q-line fix; every acceptance number is on
this code), then docs, scripts and evidence. Committed locally, not pushed (no GitHub credentials on this host; the
order needs no push). ProtoMegaBot2's bench/sc-fe and route1a are untouched.

### Item 1: hash-consing at export

Both exporters (export_kb3.py hashcons(), cpx_exp.c hashcons()), default on, K3_HASHCONS=0 for main's bytes. After the
export, nodes with the same op, printed constants, canonical children and **full map label** become one. They are
renumbered in order of first occurrence, and query roots and 'cpu fold' label ids are renamed. Values cannot change: each
canonical node computes the value of every node it replaces, by induction over the order. I keyed on the full label,
not P4B's label prefix. The prefix (793 nodes on w2) merges nodes whose map labels differ by the ' = STMT' annotation,
and the map is read by the proof renderer, the certificate registry and the containment checker. The full label gives
852.

| | before | after |
|---|---|---|
| w2 nodes | 2035 | 852 |
| w2 / corpus values (k3, k4 exact) and proof text | | identical, 96/96 programs (exporter/regress.tsv) |
| corpus nodes (96 programs) | 6785 | 3608 (45 programs change) |
| w4 / 10x-w4 nodes | 3220 / 32200 | 1610 / 16100 (repeated queries share trees), values identical |
| Py vs C, p2c corpus | 96/97 (main) | 96/97 BYTE_EQ; the 97th fails in both, as on main |
| w2 interval replay (cold verification), median of 3, same chain | 1044 ms | **671 ms** |
| w2 exact replay; oracle+emit+replay (interval) | 96; 1151 ms | 65; 761 ms |
| w2 C export | 474 ms | 495 ms |
| w2 warm interval / exact (vs chainer b100, 19.0 s) | 23 / 15 ms | 14 / 10 ms (1357x / 1900x) |
| w2 interval certificate | 452 certified nodes, 8 intervals | 334, 6 (oracle 14/14 contained; a shared node's influence is now summed over all its paths) |

A bug found on the way: the first C version also renamed the Q line's k field. p4c_regress.sh caught it on 4 suite
tests, which w2 and w4 had missed because k = 1 happened to equal canonical id 1. It is fixed in ebe64a7, and a first
acceptance chain on the buggy build was killed and not used.

### Item 2: the family

gen_w4.py --paths 100, seed 20261201 (the committed default). Generator sha256: gen_w4.py 20b94ecea78f543a...,
gen_workloads.py f78a857731bebb7f.... Family sha256 fb1a275c448a710f22dfd4ef9f82b2ad4662724a5949272447d6b2d7ceb39af2
(72 MB; regenerate it, not committed). 399,200 compileadds, 200 queries, 32,200 nodes (L/A/M, one 161-node tree per
query). Canary through the same path: w4 gives 20/20 bit-equal to pln_kernel4 --exact and equal to S1's kernel2
answers. **main's C exporter cannot export the family.** The per-query KB snapshot is copied and fully re-grounded for
every query, and the query scan re-sorts every atom's text per query, with all of it held until the export ends:

| paths | main | CPX_SNAP_SHARE=1 |
|---|---|---|
| 10 (w4) | 3.0 s, 462 MB | 0.41 s, 68 MB |
| 20 | 13.3 s, 1.76 GB | 0.96 s, 134 MB |
| 40 | aborts at a 3 GB cap | 2.7 s, 264 MB |
| 100 (10x) | aborts at the cap (uncapped: watchdog kill at 6.8 GB) | 11.6 s, 664 MB |

CPX_SNAP_SHARE (opt-in, cpx_exp.c) shares a snapshot's facts and grounding with the previous identical snapshot and
reuses the sorted pool. It is byte-identical on w4, 2x and 97/97 corpus programs.

### Item 3: exact closure against the eps = 1e-3 pruned kernel

bench/sc1/p4c/pln_prune.c holds two kernels. The exact one is pln_kernel4's exact semantics, evaluated from scratch per
query. The pruned one is P4A's influence-mass pruning extended to And: gain 1, with a product enclosure (default; the
natural interval extension of the kernel's own product, valid whatever the correlation, C = 0 by telescoping) or a
Fréchet enclosure ([max(0, Σl - (k-1)), min h]; its excess enters E_s like the X hull excess). It never evaluates
pruned sub-DAGs. A one-pass check proves 'nothing prunable at any ladder tau' before the ladder runs. Mass pruning
stays behind P2H's nonnegative weight-domain guard.

| per query, median of 101, sum of 200 | round 1 | round 2 | round 3 | vs exact |
|---|---|---|---|---|
| exact closure | 0.585 ms | 0.527 ms | 0.527 ms | 1 |
| pruned, product | 1.330 ms | 1.246 ms | 1.243 ms | **0.42x** |
| pruned, Fréchet | 1.379 ms | 1.243 ms | 1.249 ms | **0.42x** |
| strength only (no confidence arithmetic; no certificate) | 0.137 ms | 0.135 ms | 0.145 ms | 3.9x |

eps = 1e-3, both enclosures: 0/200 answers pruned (minimum influence over prunable nodes = 1, exactly, in all 200).
Certified E_s = 0 and confidence width = 0 on 200/200 (<= 1e-3). Measured error = 0 on 200/200 (<= bound). The
certified/measured ratio is 0/0 on every answer: nothing was approximated. Why: every leaf strength is 1.0, and every M
node is P = (1.0, c), N = (0.0, 1.0) (8000/8000), so every gain is 1 and each answer is a tree whose root strength is
the product of 81 leaf strengths. Its derivative with respect to any node is 1, so pruning any node makes the true
range [0, 1]. That is not looseness of the bound.

Soundness control on answers where pruning removes nodes (pln_prune --force D: every prunable node at distance >= D
pruned), 200 answers each, product and Fréchet: D = 2, 4 and 6 prune 3, 9 and 27 nodes per answer. 200/200 contained,
measured strength error 1, certified E_s 3, 9 and 27 (ratio 3, 9, 27 on every answer: the pruned siblings' influence
is summed, their joint effect clipped at 1). Confidence intervals are [1e-6, 1]. Time 0.26x, 0.078x and 0.022x of
exact: a box evaluation (MP confidence over K = 32 pieces, outward) costs about 300 point evaluations.

### Item 4: the replayer

bench/sc1/p4c/p4c_replay.py (stdlib only; exact rationals; truth-value functions and outward arithmetic from P3A/P4A's
p3a_replay.py; adds And boxes, Fréchet, the force-D rule and the k = 0 proof). It checks the pruning rule, the live and
pruned sets, influences (certified >= recomputed), exact nodes bit for bit, every box (contains the recomputed one), the
pruned mass (recomputed <= certified <= eps_s), and the composed bound (E_s >= mass + Σ iota (excess + slack), root
width <= E_s, eps). Results: eps sets 200/200 + 200/200 ACCEPT. Force sets 6 x 200 ACCEPT, 1,200 answers with pruned
nodes. Seeds: 12/12 rejected with the expected reason (k claimed with nothing pruned, exact value 1 ulp, root changed,
mass over budget, E_s over eps, record dropped, box narrowed 1 ulp, mass understated, influence understated, E_s
understated, E_s below root width, box node claimed pruned), and 2/2 nulls accepted.

### Item 5: the slowest step

Scale test: the export, at 11.1 s against 0.53 ms for all 200 exact answers. Its profile is 51% query scan (each
query's pattern matched against every one of 399k atoms) and 40% grounding (two: base and the shared snapshot).
**Proposed replacement:** look query candidates up in the ground index instead of scanning; let the first snapshot
share the base's grounding; make CPX_SNAP_SHARE the default and port it to export_kb3.py. Expected about 3 s at 10x,
linear, with no byte changed. On the served w2 path after hash-consing: the interval replay (671 ms) is still the
slowest cold step. **Proposed replacement:** outward float arithmetic in the replayer (RN, then one ulp outward;
sound since RN is within half an ulp), with the kernel's boxes widened by the same ulp (spec p4a-iv-2), plus P4A's
stored ladder index.

### Acceptance

| check | result |
|---|---|
| 1. measured <= certified, certified <= 1e-3 | 200/200 and 200/200 (both enclosures); forced controls 1,200/1,200 measured <= certified |
| 2. speed | **0.42x: NO-GO**; certified/measured ratio 0/0 at eps (nothing approximated), 3 / 9 / 27 in the controls |
| 3. hash-consing | values bit-identical on w2 (14/14) and the corpus (96/96, with proof text); nodes and replay times above. Two intended output changes, not one: the export node count, and on the opt-in P4A w2 interval contract (--serve-iv) 8 intervals become 6 (q10, q12 become exact points) because a shared node's influence is now summed over its paths; every box still contains the oracle (14/14) and the replayer accepts |
| suite RUNS=3 rep1 | gates 120/120 EQ, VIOLATION 0, floor 1.14x, served **54/91**, 0 wrong, routed 29 at 2.49x, all 40 at 1.89x, P2H 39/39, P3A 39/39 ACCEPT, CKD_TIMEOUT 0 |
| suite RUNS=3 rep2 | gates 120/120 EQ, VIOLATION 0, floor 1.25x, served **53/91**, 0 wrong, routed 28 at 4.43x, all 40 at 1.87x, P2H 39/39, P3A 39/39 ACCEPT, CKD_TIMEOUT 0 |
| 1a RUNS=3 | gates 39/39 EQ, VIOLATION 0, floor 1.00x, 3.19x, FB 11/11, TV-EQ 14/14, proof 19/0, P3A 13/13 |
| suite RUNS=3, review 1, hash-consing on (this branch) | gates 120/120 PASS, VIOLATION 0, floor 1.12x, served **55/91**, 0 served outside kernel-exact, routed 30 at 2.52x, all 40 at 1.91x, P2H 39/39, P3A 39/39 ACCEPT |
| same window, hash-consing off (K3_HASHCONS=0, main's export) | gates 120/120 PASS, VIOLATION 0, floor 1.16x, served **55/91**, 0 served outside kernel-exact, routed 30 at 2.58x, all 40 at 1.96x, P2H 39/39, P3A 39/39 ACCEPT |
| flags off vs 5ebced9 | maint 5/5 SAME; same 5/5 SAME, the only log difference the intended EXPORTCMP DIFF on main's side (main's Python exporter vs this tree's hash-consed C export) |
| fixtures, joint, P4A w2 checks | pass; oracle 14/14, ACCEPT, warm = cold, bad certificate rejected, seeds 34/34 |
| no note-derived content | the diff is code, scripts, docs and generated/measured logs; the family and w2 are synthetic generator output |

**Served below 55/91.** rep1 kept explicit_exists (#4, #14; median 1.055) and negated_evidence_merge (#9; 1.093). rep2
kept explicit_exists (1.035) and py_acceptance_s10_t2/t3 (#85; 1.047, 1.106), and served negated_evidence_merge.
P4B's rep1 (evidence/p4b-2026-12-07/acceptance/e2e_rep1.table.md) routed explicit_exists at 1.05x, negated_evidence_merge
at 1.36x and py_acceptance_s10_t2/t3 at 1.18x; an earlier version of this report said "1.10-1.27", which was wrong
(review 1). explicit_exists sits on the gate's threshold on main as well. Cost-gate A/B on explicit_exists and negated_evidence_merge, hash-consing off and on,
alternating, 2 pairs: explicit_exists KEEP in all four (off 1.061 and 1.074, on 1.006 and 1.072), and
negated_evidence_merge ROUTE in all four. So main's export is kept the same way. The served count is the gate's
measurement of borderline files on this host today, not this change. I did not loosen the gate or rerun until 55
appeared.

### Decisions for cos

1. Served >= 55/91: met on the review-1 run (55/91, and 55/91 with hash-consing off in the same window), not met on
   the first two (54, 53). Accept it as met, with the threshold's sensitivity to borderline cost-gate files noted.
   (Changed from review 0, where this was posed as open.)
2. CPX_SNAP_SHARE stays opt-in here. Make it the default (with a Python port), as a task?

### Limits

- One family. Read the NO-GO as "for gen_w4's family shape", not for PLN at large. It comes from w4's constants
  (strength 1 everywhere, every gain exactly 1), so the 1e-3 bound is only ever certified on answers where nothing was
  pruned, and the forced controls that do prune certify E_s = 3, 9, 27 on [0, 1]: sound but vacuous. The order's
  "useless if the exact closure is already cheap" clause applies here (2.6 µs per query). A family with weak rules (gains well below
  1) would have prunable nodes; this test says nothing about it beyond the 300x box-evaluation cost.
- The exact kernel timed is pln_prune's port of pln_kernel4's evaluator; its answers are bit-equal to pln_kernel4 on
  200/200. Timings are in-process medians on a shared host (load 3-4).
- Fréchet applies to strength only. Confidence is not an event probability, so both modes use the prod-conf enclosure.
- CPX_SNAP_SHARE exists in C only. The Python exporter cannot export the 10x family.
- t_exp segfaults (rc 139) on a missing input file. Pre-existing on main, not in this diff; left for a follow-up.
- The force-D controls are a test device, not a pruning rule to serve.

## Review 1 (reviewer.claude, needs_information): response

1. **Served >= 55/91.** New evidence: a full-suite RUNS=3 A/B in one window (scripts/rv1.sh; review1/), the same
   binaries as rep1/rep2 (cetta 40a16c29, t_cc 5fc483b7, t_cert 1dd658e3), hash-consing off first (K3_HASHCONS=0, main's
   export bytes), then on, under the bench lock, load 2.5-2.9 (rep1/rep2 ran at 3-4 alongside my own scale work).
   Off: 55/91, on: 55/91; gates 120/120 PASS, VIOLATION 0, 0 served outside kernel-exact, P2H 39/39, P3A 39/39 ACCEPT
   in both. Both runs kept the same 8 files (explicit_exists at median 1.095 off and 1.067 on, "undecided_at_nmax");
   negated_evidence_merge and py_acceptance_s10_t2/t3, kept in rep1/rep2, were routed in both. Summaries by
   scripts/rv1_summ.py, which reproduces rep1's and rep2's 120/120, floors and 54/53 from their raw outputs
   (review1/summary.txt). The tree was dirty (dirty=1) only in this RESULT.md during the runs; no code differed. One run
   per arm; I did not rerun until a number appeared, and I report the earlier 54 and 53 alongside.
2. **NO-GO scope.** Agreed and stated in the Limits: the NO-GO is for gen_w4's family shape (all gains exactly 1), the
   order's family. The certified 1e-3 bound held only where nothing was pruned, and the forced controls are sound but
   vacuous on [0, 1]. A family with gains below 1 is untested.
3. **Second intended behaviour change.** The opt-in w2 interval contract changes (8 intervals to 6; q10, q12 become
   exact points) because a shared node's influence is summed over its paths. Now listed in acceptance row 3 next to the
   node-count change; every box contains the oracle and the replayer accepts.
4. **Minor.** t_exp's segfault on a missing input file is pre-existing and listed in Limits. CPX_SNAP_SHARE has no
   Python port (Limits; part of the proposed follow-up). The base: the true merge base is 5ebced9, not 572cf8de.
   P4B's rate for explicit_exists is corrected to 1.05x (the earlier "1.10-1.27" was wrong).
