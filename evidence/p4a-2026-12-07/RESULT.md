## Summary

The order asked whether w2's 14 queries can be answered natively under a declared observation contract, each with a
certified interval for s and c that contains the exact full-closure value and is checked by the independent replayer,
and how fast that is end to end. Yes, with one caveat on what "full closure" covers. A program now opts in with an
override file (contract observation:full-closure-interval with a budget eps_s, eps_c, or observation:full-closure-tv for
exact values) and the flag P4A_W2=1; the default is unchanged. The fixed kernel propagates "no proof" (order item 4),
and changes none of the 131 answers P3B's certificates hold. Under the contract all 14 w2 queries are answered
natively: 12 carry a numeric interval (3 of nonzero width, from pruning, and 9 exact points) and 2 (q11, q13) are
certified "no proof". Every certified interval contains the exact closure value computed by the fixed exact kernel:
14/14 for the interval certificate and 14/14 for the exact one. The replayer accepts both and rejects all 36 seeded bad
bounds of 18 kinds with the matching reason. Warm, the native answer takes about 12 ms (interval) and 9 ms
(exact) against 19.5 s for the chainer at budget 100, about 1,600x and 2,200x. Suite and 1a acceptance hold
(the suite needed a rerun because a known borderline program fell to 0.85x in run 1; the rerun passed with floor 1.00x), flags off is byte-identical to main 33f6af8, and the router's checker client can no longer hang.

The caveat, which needs a decision: the "full closure" is the closure over the DAG the exporter builds, and that DAG
misses proofs the chainer finds on 4 of the 14 queries (q1, q2, q11, q13). At budgets 500-2000 the chainer reports a
higher confidence there, or a proof where the closure has none, which a superset of its proofs could not do. For q11 the
cause is traced to the exporter: it caches a node it built while cutting a cycle and reuses it where there is no cycle.
So the contract's values are exact for the exporter's DAG but are not the chainer's budget-to-infinity limit on those 4
queries. Fixing the exporter is a separate task and should come before anyone relies on those values. On w2 the
approximation saves no time (the closure is about 33 nodes per query); whether pruning pays is the scale test's question.

## Details

Branch hive/t-2026-12-07-cettapack-sc-p4a-w2-intervals in wt/p4a, from cettapack main 33f6af8 (P3B merged, so no
Supersedes line). Design: docs/p4a-w2-intervals.md. Evidence: evidence/p4a-2026-12-07/ (README.md has the builds,
commands, the code each run used and the sanity-gate ledger). ProtoMegaBot2's bench/sc-fe and route1a.sh are untouched.
Commits: 74a2fd3 (pln_kernel4, zero-change script), 317b35c (contracts, replayer, emitter, served path, oracle),
5a7607b (FIFO timeout, binary-search budget search, seeds, ratio, contract test, timing harness), 896285e (budget table);
the code was frozen there and the acceptance chain ran on it; f457b43 and later add only docs and evidence.

### Item 1: the observation contract and the opt-in test

Two contracts in P2H's vocabulary: observation:full-closure-tv (exact) and observation:full-closure-interval with
eps_s and eps_c. They are read from the program's override file, written into decl.json ("p4a") and the manifest summary
("p4a_eps") by both t_cc's C derivation and p2h_decl.py (byte-identical, P2H_VERIFY OK), and are part of the key
(component decl = sha(registry, override)). At load a full-closure observation is covered only by the same declaration;
a bad budget, a budget on the exact contract and a weight domain that is not nonnegative are refused. The served path
is bench/sc1/p4a/p4a_serve.sh; it does anything only with P4A_W2=1.

Contract test (p4a/contract.out), the P2H pattern: the w2 program declaring the interval contract is ACCEPTED where
observation:full-closure-interval is required (status MISS, built and accepted) and REFUSED where ordered-stream is required (the router's
context: contract:observation:full-closure-interval<ordered-stream) and where the exact contract is required. The exact
declaration is accepted only for itself. eps_s = 2 is refused (p4a:eps-invalid), eps lines on the exact contract are
refused (p4a:eps-on-exact-contract), and the undeclared program is refused for both full-closure requirements and
accepted for ordered-stream. Without P4A_W2 the served script runs the chainer: its output is byte-identical to the b100
plain output (chain.log).

### Item 4: the kernel fix and the zero-change check

pln_kernel4.c: pln_kernel3's ops and formulas with "no proof" propagating through M, C, V, W, U, and X/R skipping empty
proofs (empty when all are). Zero-change (p4a/zero_change.tsv, p4a_zero_change.py against P3A's t_cert witness and
pln_kernel3): 131/131 certified answers bit-identical (52 router packs, w1 7 packs, w3, w4, brag); 220 of 226 query roots identical to both the old in-process kernel and pln_kernel3; the 6 changed roots are w2's q1, q11, q13, counted twice because the 1a router entry of w2 and the w2 pack are the same DAG. The only changed roots are w2's q1 (0.663975/0.0814 -> 0.999957/0.0166), q11 (0.449976/0.0545 ->
no proof) and q13 (0.999803/0.0037 -> no proof), each with an empty child below. No served value changed (the router
serves no w2 query). Under the replayer's default semantics, now the fixed kernel's, the w2 certificates are accepted
without --empty-proofs skip: the exact one 14/14 answers (474 nodes), the interval one 14/14 (202 certified nodes). Every
P3B certificate is accepted again under both the new default and P3A's strict semantics (router 52/52, w1/w3/w4 + brag 10/10, in both modes), and P3A's 60
seeded bad certificates are still rejected with their reasons (60/60, null 62/62).

### Item 2: intervals, pruning and the composed bound

Specification p4a-iv-1 (doc section 4). Exact nodes are the exact kernel's bits. Pruned nodes (influence mass iota <=
tau = 2^-k, supported sub-DAG of L M C V W X with constants in [0, 1], not structurally empty) become [0, 1] x [0, 1] and
are not evaluated. Boxes propagate by outward-rounded interval arithmetic that encloses the kernel's floating-point
value (Lemma 1); the MP strength uses its affine form with a proven 2^-51 slack (Lemma 2); the confidence is the natural
extension of ideal-mp-confidence over 32 pieces; X takes the hull of the children that can still win. Mass = the sum of
the pruned nodes' influence, nonnegative and constant-only; the budget is mass <= eps_s; pruning needs a nonnegative
weight domain. The composed bound is E_s = Sigma mass + Sigma_X iota * hull excess + 2^-48 Sigma_MPbox iota + C n^2 w^2
with C = 0: the gains of M, C, V, W are constants and the X hull is additive, so the second-order term vanishes (for
product ops it would be C = e/2 when nw <= 1, derived in the doc; no product op is prunable here). The theorem "root
strength width <= E_s" is checked by the kernel at every step and by the replayer. The confidence has no a-priori
composition (its local gain exceeds 1); its interval is the box and the budget checks its width. w2 has no conjunction,
so Fréchet bounds are not used: for this observation a conjunction's value is the independence product, which the
product of boxes encloses for any correlation; Fréchet bounds belong to the interval-andor contract (doc 4.6).

Budget for w2: eps_s = 2^-13, eps_c = 2^-7, the tightest power-of-two pair at which the eps > 0 mode approximates
(p4a/eps_sensitivity.tsv: at 2^-16/2^-10 every answer is exact; at 2^-13/2^-7 three intervals, 6 pruned nodes; looser
budgets give the same three answers with fewer pruned nodes and confidence widths up to 0.0126). The exact variant
(observation:full-closure-tv) is reported too: 14/14 bit-exact, accepted.

### Acceptance 1: the per-query table (p4a/w2_answers.tsv, oracle_check_*.tsv, oracle_values.tsv has float.hex)

| q | statement | exact full closure s / c | certified interval s; c | width s / c | pruned nodes, mass (budget 2^-13) | k | certified/measured s / c | oracle | chainer b100 (info) |
|---|---|---|---|---|---|---|---|---|---|
| 0 | (Inheritance e_nested c_tower) | 0.9999565278 / 0.015075 | [0.9999214373, 0.9999635592]; [0.0141805, 0.0188055] | 4.21e-05 / 0.00463 | 2, 2.55e-05 | 16 | 1.5 / 1.63 | contained | empty |
| 1 | (Inheritance e_savings c_soil) | 0.9999572915 / 0.0165737 | exact (width 0) | 0 / 0 | 0 | 0 | exact / exact | contained | 0.999971 / 0.00158401 |
| 2 | (Inheritance e_item c_noisy) | 0.7175507044 / 0.884614 | exact (width 0) | 0 / 0 | 0 | 0 | exact / exact | contained | empty |
| 3 | (Inheritance e_percent c_noisy) | 0.7175511047 / 0.884718 | exact (width 0) | 0 / 0 | 0 | 0 | exact / exact | contained | empty |
| 4 | (Inheritance e_resets c_tower) | 0.9999603464 / 0.0183305 | [0.9999498617, 0.9999635592]; [0.0183305, 0.0188055] | 1.37e-05 / 0.000475 | 3, 3.91e-05 | 16 | 1.88 / 1 | contained | 0.999986 / 0.00161642 |
| 5 | (Inheritance e_turning c_tower) | 0.9999625879 / 0.0181138 | exact (width 0) | 0 / 0 | 0 | 0 | exact / exact | contained | 0.999987 / 0.0037093 |
| 6 | (Inheritance e_with c_fermentation) | 0.9999774009 / 0.0258889 | exact (width 0) | 0 / 0 | 0 | 0 | exact / exact | contained | empty |
| 7 | (Inheritance e_similar c_tower) | 0.9999564911 / 0.0154464 | exact (width 0) | 0 / 0 | 0 | 0 | exact / exact | contained | 0.999985 / 0.00301736 |
| 8 | (Inheritance e_equatorial c_noisy) | 0.7175533242 / 0.885257 | exact (width 0) | 0 / 0 | 0 | 0 | exact / exact | contained | empty |
| 9 | (Inheritance e_kestrels c_tower) | 0.9999916862 / 0.0801738 | exact (width 0) | 0 / 0 | 0 | 0 | exact / exact | contained | 0.999997 / 0.0206448 |
| 10 | (Inheritance e_nested c_carbon) | 0.6495098902 / 0.0589291 | [0.6494609189, 0.6495609214]; [0.0580734, 0.059031] | 0.0001 / 0.000958 | 1, 0.0001 | 2 | 48.5 / 1.27 | contained | empty |
| 11 | (Inheritance e_savings c_panel) | no proof | certified no proof | - | - | - | - | contained | 0.677693 / 0.0295063 |
| 12 | (Inheritance e_item c_five) | 0.7091613039 / 0.0737646 | exact (width 0) | 0 / 0 | 0 | 0 | exact / exact | contained | empty |
| 13 | (Inheritance e_percent c_telescope) | no proof | certified no proof | - | - | - | - | contained | empty |

Certified error = half the interval's width; measured error = the distance from its midpoint to the exact value; ratio
= certified / measured (exact rationals; exact answers have both 0). Oracle containment: interval certificate 14/14 contained,
exact certificate 14/14 bit-exact. Replay: both ACCEPT, --coverage all, references served and oracle.

Seeded bad bounds (p4a/seeds/seeds.tsv, confusion.tsv; p4a_seeds.py, seed 20261210, each re-hashed to be
self-consistent): 36 seeds of 18 kinds, 36/36 rejected with the matching reason; null controls (as is, and re-hashed without a change) 2/2 accepted.

| kind | ANSWER_LIST_MISMATCH | COMPOSED_BOUND | EPS_EXCEEDED | EPS_MISMATCH | IV_NOT_CONTAINED | MASS_OVER_BUDGET | MASS_UNDERSTATED | ORACLE_OUTSIDE | PRUNE_RULE |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| narrow_1ulp | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 |
| lower_raised | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| swap_s_c | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| node_box_narrowed | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| forgery_point | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 |
| mass_over_budget | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 |
| mass_understated | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 |
| iota_understated | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 |
| pruned_above_threshold | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| tau_lowered | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| tau_off_ladder | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| dropped_pruned_record | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| sigma_width_understated | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| C_changed | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| eps_understated | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| width_over_eps | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| oracle_outside | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 |
| empty_flip | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

The guidance's "independence product substituted for Fréchet" seed has no target (no conjunction). Two first drafts of
seed kinds were themselves wrong (halving tau on q10 kept the same pruned set, and widening q0's interval upward hit 1.0
and stayed within eps); both certificates were valid, the replayer accepted them, and the generators were fixed to
produce really bad bounds (tau just below the largest pruned influence; widening downward).

### Acceptance 2: timing and the cost ledger (p4a/timing/summary.md)

Plan method: a fresh process per run, arms interleaved with the order alternating per round, RUNS=3, medians,
under flock /tmp/cettapack-bench.lock, pop-os (shared). Native = p4a_serve.sh with a warm cache (signature hit and the
accepted certificate): t_cc lookup + pln_kernel4 + the shell wrapper. Every run's output was checked: 9/9 runs equal to
their reference (the accepted served output, or the chainer's b100 plain output).

| arm | runs (ms) | median | vs chainer b100 |
|---|---|---|---|
| chainer at budget 100 (the plain program) | 19354, 19507, 19574 | 19.5 s | 1x |
| native, observation:full-closure-interval | 12, 11, 12 | 12 ms | 1,626x |
| native, observation:full-closure-tv | 9, 9, 9 | 9 ms | 2,167x |

Cost ledger (medians of 3 cold runs, each with a fresh cache): Cs = the cold build (t_cc MISS with the in-process C
export) 470 ms (interval) / 467 ms (exact); Vs = oracle + certificate emit + replay = 387 ms (38 + 42 + 307) / 129 ms
(39 + 42 + 48); Di = the warm key lookup 1-2 ms; Tij = pln_kernel4 answering all 14 queries 4 ms / 1 ms. Break-even
K = (Cs + Vs) / (B - E) = 0.044 / 0.031 runs: the first request already pays for the build and the check.
Certified/measured error ratios: in the per-query table (1.0-1.9 for q0 and q4, 48.5 and 1.27 for q10's strength and
confidence; exact answers have both errors 0).

### Item 5: the FIFO timeout (p4a/fifo.out)

Fake checker daemons in the router (accept_p2f.sh on e2e_direct, P2F_EDIT=1, P3B_CKD_TMO=2 s, cold path):

| daemon | what happened | P3A_CERT line | run |
|---|---|---|---|
| takes a request, then exits without answering | the fake read both requests (taken=yes); 2 CKD_TIMEOUT lines | emit and replay ACCEPT, via=process ckd_timeout=1, 2.03 s each | completed, 5.7 s |
| alive, never reads | 2 CKD_TIMEOUT lines | ACCEPT, via=process ckd_timeout=1 | completed, 5.5 s |
| dead (stale pid) | immediate fallback | ACCEPT, via=process, 30 ms | completed |
| the real long-lived daemons (control) | answered | ACCEPT, via=checkd, 5 / 3 ms | completed |

The first version of the watchdog left its sleep holding the command substitution's pipe, so every daemon call took the
full timeout (2 s with the real daemon); the test caught it and the watchdog's output is now detached. In the suite and
1a runs every certificate call went through the daemons (via=checkd 78 + 26, via=process 0, CKD_TIMEOUT 0).

### Item 6: the slowest step

Warm interval path, 20 fresh processes per step (p4a/timing/summary.md): shell start < 1 ms; t_cc lookup 2 ms; pln_kernel4
--serve-iv 4 ms (of which parse 0.42 ms, exact evaluation 0.06 ms, budget search and printing 3.05 ms); whole request 11 ms;
the exact contract's pln_kernel4 1 ms, whole request 9 ms. Before the replacement the budget search was the slowest
step: the linear scan over k cost 10.2-11.8 ms (pln_kernel4 13 ms, request 19-20 ms in the development timing). It is
now a binary search over k: identical output for five budgets, about 3.5x faster. The slowest piece left in a warm
request is the shell wrapper (about 5 ms of sh, sed and dirname around 3-5 ms of real work); the replacement is a single
C front end that reads the override, looks the key up and answers in one process (not built: a t_cc + pln_kernel4
merge). A cheaper next step for the kernel: store each answer's accepted k in the pack at verification and evaluate once.
Cold path: the replay (307 ms, exact-rational interval arithmetic with 32 pieces) and the C export (470 ms).

### Acceptance 3: default behaviour unchanged

| check | result | evidence |
|---|---|---|
| suite RUNS=3, run 1 (served_run.sh; P2F_EDIT=1, P2H, P3A, P3B on; this tree's t_cc, replayer, ckd_call) | gates 120/120 PASS, VIOLATION 0, served 55/91 kernel-exact (P3B 55/91), served outside kernel-exact 0, routed 29 files 2.73x, all 40 1.86x, P2H_VERIFY 39/39, gen_lazy_inc identity 40/40 SAME, P3A certificates 39/39 ACCEPT (via=checkd); **floor 0.85x: e2e_explicit_exists** | acceptance/e2e_rep1.* |
| why the floor failed | explicit_exists is the known borderline program (P3A routed it, P3B kept it). Here probation measured 1.14x and routed it; the three timed rounds then gave 0.85x (median 2883 ms vs 2437 ms) under load 3-4, while the cost gate's running median (1.06) kept it routed. Nothing P4A changed is on its answer path (its replay and key check are P2H/P3A code; P4A changed only the background certificate check and the client's timeout) | acceptance/e2e_rep1.explicit_exists.log |
| suite RUNS=3, run 2 (rerun, same code) | gates 120/120 PASS, VIOLATION 0, **floor 1.00x** (explicit_exists 1.01x kernel, kept on the chainer by the cost gate), served 55/91 kernel-exact, served outside kernel-exact 0, routed 30 files 2.55x, all 40 1.94x, P2H_VERIFY 39/39, gen_lazy_inc identity 40/40, P3A certificates 39/39 ACCEPT (via=checkd 78, via=process 0, CKD_TIMEOUT 0) | acceptance/e2e_rep2.* |
| 1a RUNS=3 (acc_chain.sh) | gates 39/39 PASS, floor 1.00x, sum of medians 3.01x (P3B 3.07x), FB gate 11/11 PASS (2 chainer-only NA), TV-EQ 14/14, proof check 19 match / 0 miss, P2H_VERIFY 13/13, gen_lazy_inc identity 12/12, P3A certificates 13/13 ACCEPT (via=checkd), VIOLATION 0 | acceptance/acc_* |
| flags off vs main 33f6af8 (P2F_EDIT unset; P4A outputs in the forbidden list) | MODE=same 5/5 SAME; MODE=maint (main's t_cc, a reproducible build of 33f6af8 with P3B's hash b3cd45f4) 5/5 SAME | flagsoff/ |
| fixtures | P2H CONTRACT_TEST 2/2, MERGE_TEST 1/1, SCOPE_FIXTURE 3/3; quantum 13/13 (checks disabled: 7/13, 6 FAIL as designed); partial-stream SP_VERDICT PASS | fixtures/ |
| joint tests | kernel/joint 44 OK, kernel/joint_bounds 9 OK | tests/ |
| P4A default off | p4a_serve.sh without P4A_W2: the chainer, output byte-identical to the b100 plain output; no suite or 1a program has a P4A override | chain.log |

### Independence

P3A's check, rerun on the extended replayer with both w2 certificates (p4a/indep_*.out, independence/): static imports
are standard library only (hashlib, json, math, os, re, struct, sys, time, fractions), no dynamic loading; a real replay
under an audit hook opened only the certificate and its context files. Shared code: 0 shared lines with the kernels
(pln_kernel3/4, tvf3.h, p4a_iv.h, the in-process kernel) and the C exporter; 1 with export_kb3.py ("from fractions import
Fraction"). 'Other' 8-shingles: P3B had none; the new P4A code has a few, all naming coincidences of the same author for
the same reference expressions or Python idioms, not shared logic: (bsa - bsn) * (bsa - bsn) (tv_formulas.metta's
squared branch difference, named as in tvf3.h; 4 shingles, also matched in export_kb3.py and cpx_exp.c), the hull excess
(sh, sl), mws) (2, with pln_kernel4.c), the eps token idiom .lstrip(STR).lower().startswith(STR) (7, with p2h_decl.py)
and generic indexing x[0], x[1] / r[2] (5, with export_kb3.py). Renaming them is cosmetic but would change router-path
code after the acceptance runs, so it is left as a follow-up nit.

### Sanity gate

Recorded in evidence README.md: pilot canary and forced bad certificate through the router (gate passed before the long
runs); the exact contract as a known-answer canary through the served path (14/14 bit-exact to the oracle); a forced bad
P4A certificate dropped through the served path (REJECT IV_NOT_CONTAINED, no put, the next lookup NOREPLAY); every timed
run's output checked (0 BAD); the default (P4A_W2 unset) byte-identical to the chainer; seeds and null controls; the rerun
after the floor miss.

### The full closure and the chainer's limit (the open item)

Table in doc section 3. The closure equals the chainer at b500-b2000 bit for bit on q4, q5, q7, q9, q10, and dominates
it on q0, q3, q6, q8, q12, as a superset of proofs must under max-confidence selection. On q1 and q2 the chainer reports
a higher confidence (0.01811 vs 0.01657; 0.9022 vs 0.8846), on q11 and q13 a proof where the closure has none. q11 traced:
the chainer's proof runs c_much -> c_telescope -> c_soil (by inh_telescope) -> c_fermentation (by inh_soil) -> c_panel
(inverted inh_panel). The DAG's c_fermentation node (397) was built while c_soil was on the exporter's demand stack, so
the edge c_soil -> c_fermentation was cut as a cycle, and the cut node was reused under c_panel where no cycle exists.
q1, q2, q13 were not traced. Decision needed (cos / andy): accept the contract as "closure over the exporter DAG" for now,
or fix the exporter first (memoize only nodes built without a cycle cut, or SCC-aware tabling, in export_kb3.py and
cpx_exp.c, then re-run this task's checks).

### No note-derived content

Nothing was read from Ben's notes (scratch/ben-notes or copies). The diff is code, a design doc, scripts, logs and
certificates. From the notes I used only what the order and the plan state in their own words: the composition rule
"Sigma width + O(n^2 w^2)", "Fréchet bounds for And when correlation is unknown", "mass-based pruning only for
nonnegative weight domains", "p-box reduced to bounds". Every bound was derived here from tv_formulas.metta (the image
copy, sha256 47cc63d8..., the replayer names its lines) and textbook interval arithmetic: outward rounding, the
Fréchet-Hoeffding bounds (stated, not used), the affine and range lemmas and the composition theorem in doc section 4,
and the (1 + w)^n - 1 <= nw + (e/2)(nw)^2 bound for products.

### Limits

- The closure is the closure over the exporter's DAG; on q1, q2, q11, q13 it misses chainer proofs (above).
- The approximation saves nothing on w2; three answers are intervals only because the budget allows it.
- Pruning is defined for L M C V W X; other ops are evaluated exactly and block pruning below them; And/Fréchet in
  pruned paths is left to the scale test.
- The confidence interval has no a-priori composition bound, only the computed box and the budget.
- The served observation is the per-query answer; the program's other prints are not reproduced.
- The replayer may reject (never accept wrongly) a certificate whose kernel-side influence rounding puts a node exactly
  at the threshold where the exact value falls below it; this did not occur.
- Not pushed: git push -u origin hive/t-2026-12-07-cettapack-sc-p4a-w2-intervals failed for lack of GitHub credentials on this host (the branch is committed locally, head f61fe51 plus this RESULT commit; origin/main is still 33f6af8, so nothing to merge).
