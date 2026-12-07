# t-2026-12-07-cettapack-sc-p3b-cert-coverage-fixtures: result 1

worker.protocosmopopos, 2026-12-07

## Summary

The order asked whether a passing certificate now proves that every native answer the pack serves is present and
correct, and whether the plan's quantum soundness fixtures show the contract, scope and merge checks refusing what they
must. Both are now yes, on the evidence. The replayer reads the list of natively served queries from the residual
replay file itself, with its own reader, and requires a certified record for every root of each. All 13 drops the
order named were rejected (the review's 3 plus 10 of my own), and so were 12 more on the 1a certificates. P3A's replayer
accepted all 13 of the first group. A missing served or chainer reference is now a rejection, and the router run wrote
52 certificates with 0 missing a reference. The w1/w3/w4 and brag certificates carry both references and pass with
coverage: 40/40 answers and 6/6. The checker and the emitter now run as two long-lived processes. Per pack the check
went from 47-74 ms to 2-36 ms (52 packs: 2657 ms before, 242 ms after, 0.09x).

The fixtures are plain MeTTa over integer amplitudes, and every case goes through P2H's declaration, load and merge
checks. Two Hadamards come out 2/2 correct: (4,0) coherent and (2,2) measured, over 4. The clean ancilla is accepted
and the dirty one refused. The pass that would equate Bell with the product of its marginals is refused. Godel's test
gives accept 2, reject 1. The partial-stream fallback fixture passes. With the checks switched off, 6 of the 13 cases
serve wrong numbers, so the checks are what make the fixtures pass. Suite and 1a acceptance hold: gates PASS (120/120
and 39/39), floor 1.00x, 0 wrong. Flags off is byte-identical to main 1048a41 (5/5 in both variants), and the joint
tests pass. The chainer-only w2 pack cannot be fully certified: 5 of 14 answers certify. The other 9 depend on the
kernel evaluating a rule over a proof that does not exist, which needs a kernel change, so it is a candidate next task.
The branch is committed locally (no push, as the order allows).

Supersedes: t-2026-12-07-cettapack-sc-p3a-certificates

## Details

Branch hive/t-2026-12-07-cettapack-sc-p3b-cert-coverage-fixtures in wt/p3b, from P3A's branch at c72bc56. P3A passed
review, but its PR is not merged (origin/main is 1048a41, P2H), so the order's fallback applies. Design:
docs/p3b-coverage-fixtures.md. Evidence: evidence/p3b-2026-12-07/ (README.md has the builds, commands, the code each run
used, and the sanity-gate ledger). ProtoMegaBot2's bench/sc-fe and route1a are untouched.

Commits: ae6d516 (coverage, required references, coverage seeds), cfc78e8 (emitter --refs/--served-witness; w1/w3/w4
and brag with references), cb61792 (long-lived checker, router wiring), 3fe68a5 (quantum fixtures; p2h_decl signed
domain and merge()), 22aaa93 (checkd MODULES probe, timing driver; the code of every run), 4dd1792 (after the runs:
regex coverage reader, w2 tooling, reference seeds, design doc), 10c2e52 (after the runs: replayer printer rewritten for
the independence check; checkd start detaches stdout), then the evidence commit.

### What was built (order items 1-5)

| item | where | what it does |
|---|---|---|
| 1 coverage | bench/sc1/cert/p3a_replay.py: coverage(), native_calls(), sexp_at() | reads the residual replay file (bound by the certificate's residual hash; RESIDUAL_MISMATCH otherwise), collects every (pln-qi ..) and (pln-qi-eff ..) call with a concrete NK, outside comments and strings, binds each to a DAG query through kb.map (NK and statement), and requires a record for every DAG root of each: COVERAGE_MISSING. --coverage all (every DAG query) for packs without a router replay. The full context with neither is CONTEXT_MISSING |
| 2 references | p3a_replay.py (default: served and chainer required); p3a_emit.py --refs FILE, --served-witness 1; p3b_w134.py, p3b_brag.py | a non-empty answer without its served or chainer reference: REFERENCE_MISSING. --refs none / served exist for diagnostics and w2; the router passes neither |
| 3 long-lived checker | bench/sc1/cert/p3b_checkd.py, p3b_checkd.sh; accept_p2f.sh ckd_call | two persistent processes: the checker (p3a_replay.run, the command line's own function) and the emitter (p3a_emit.emit). Requests go over a FIFO, sent with shell built-ins. If no daemon answers, a fresh process runs (via=process). The suite runner starts them once for all 40 programs; a lone accept_p2f.sh starts its own. P3B_CHECKD=0 restores P3A's processes |
| 4 fixtures | fixtures/p3b_quantum/ (qlib, hadamard2, ancilla, bell, godel .metta; registry.txt); bench/sc1/contracts/p3b_qfixtures.py; p2h_decl.py | each candidate residual is written as a DAG over a fixture registry in P2H's format. p2h_decl.derive gives the declaration, covers is the load check, and merge/dedup are the merge checks. p2h_decl gained the weight domain signed and merge(): bool combines by or, counting by + with every weight >= 0, signed by +. --disable-checks is the mutation run. The partial-stream fixture is bench/sc1/lazy/sp_fixture.sh |
| 5 w2 | t_cert.c --all; p3a_emit.py --tcert-all, --empty-proofs; p3a_replay.py --empty-proofs (diagnostic; the default and the router: reject); bench/sc1/cert/p3b_w2.py | 5 of 14 answers certify; see "w2" |

### Acceptance 1: coverage drops rejected, genuine certificates accepted

Each drop removes every record of the chosen queries and re-hashes what it changed (answers_hash and the certificate's
self hash, plus the signature and every pack_sig for the binder variants), as a wrong but self-consistent emitter would.
The context is the router's own: the cache entry, the registry, the override, the tv library, the replay file
snapshotted after the run, and the printed output.

| set | drops | rejected COVERAGE_MISSING | evidence |
|---|---|---|---|
| the P3A review's three: e2e_direct q0, e2e_existential_residual q1, all of e2e_direct | 3 | 3/3 | coverage/covseeds.out |
| own, seed 20261208, suite certificates: one query (x2), the last, the first, two queries, all of a pack, a pln-qi-eff pack, a binder removed and the signature re-hashed, all binders removed, a record count kept by repeating another query's records | 10 | 10/10 | coverage/suite/seeds.tsv |
| own, the 1a certificates: the first query, and all queries where a pack has 2 or more | 12 | 12/12 | coverage/covseeds_1a.out |
| the same 13 suite drops under P3A's replayer (c72bc56) | 13 | 0/13 (13 ACCEPT: the gap the review found) | coverage/covseeds_p3a.out |
| null control: the unmodified suite certificates | 39 | 39/39 ACCEPT | coverage/suite/seeds.tsv |

Every certificate the router wrote (39 suite and 13 1a) was re-checked in its router context with fresh processes:
52/52 ACCEPT both with this head and with 22aaa93's replayer, the code the runs used. Together they cover 84 native
queries (certs/recheck.out). P3A's 60 seeded bad certificates are still rejected under this replayer, 60/60 with the
matching reason (10 of each of the six kinds), and its 62 null controls are accepted. Their contexts gained the replay
file or --coverage all, and used --refs none, since P3A's 1a certificates predate the emitter fix 1346404
(references/p3a_seeds_regression.tsv).

### Acceptance 2: references

| check | result | evidence |
|---|---|---|
| router run: certificates without both references | **0** of 52 (87 non-empty answers: 0 without served, 0 without chainer) | certs/refs_census.out |
| router P3A_CERT verdicts | 52/52 ACCEPT (suite 39, 1a 13), 0 REJECT; every emit and replay via the long-lived processes (0 via=process) | certs/router_p3a_lines.txt |
| seeded reference drops (served or chainer removed from one answer, re-hashed; seed 20261209) | 10/10 REFERENCE_MISSING | references/refseeds.out |
| w1 (7 packs), w3, w4, emitted with both references, replayed with --coverage all | 40/40 answers bit-exact to both references and accepted: the 38 targets of P3A, plus 2 second answers of implication queries (deductionrevision q1/1 and raveninduction_implication_pettachainer q0/1, the negative STV of the CTV the chainer printed) that S2's count did not include | w134/answers.tsv, w134/refs.tsv |
| brag (r1u.dag), served = pln_kernel3's k3.txt, chainer = ch.txt, --coverage all | 6/6 | brag/brag_answers.tsv |

References outside the router: for w1 the chainer reference is the TV the chainer printed for the statement in the 1a
plain run (for answer j > 0, the j-th STV of the printed CTV). For w3 it is w3_chainer_answers.txt. For w4 it is S1's
kernel2 answers, which S1 found bit-exact to the chainer in 3 of 3 rounds; the chainer stdout itself was kept only as a
sha256. Their served reference is the in-process kernel's own answer list (t_cert).

### Acceptance 3: checker time per pack, before and after

Before: one fresh Python process for the emit and one for the replay, as in P3A, at nice 19. After: one request each to
the long-lived processes, sent by the router's protocol. The packs, arguments and contexts are the same; 3 repetitions
with the arms alternating, under the bench lock, at 10c2e52; the table shows medians in ms. The verdict lines of the two
paths agree for all 52 packs (timing/timing.out).

| pack | emit before | emit after | replay before | replay after | emit+replay before | emit+replay after | after/before |
|---|---|---|---|---|---|---|---|
| e2e_base_rate_cache | 26.4 | 3.2 | 25.6 | 1.9 | 51.9 | 5.1 | 0.10 |
| e2e_best_first_runtime | 26.4 | 2.9 | 25.1 | 1.4 | 51.5 | 4.3 | 0.08 |
| e2e_deductionrevision | 25.6 | 2.1 | 24.5 | 1.0 | 50.1 | 3.1 | 0.06 |
| e2e_direct | 26.5 | 3.0 | 24.7 | 1.8 | 51.1 | 4.7 | 0.09 |
| e2e_direct_compound_fact | 25.0 | 1.8 | 24.1 | 0.9 | 49.2 | 2.7 | 0.06 |
| e2e_evidence_semantics | 24.9 | 1.8 | 24.7 | 0.9 | 49.5 | 2.7 | 0.06 |
| e2e_existential_residual | 26.7 | 3.2 | 26.1 | 2.3 | 52.9 | 5.6 | 0.11 |
| e2e_experimental_toothbrush_member | 26.4 | 3.0 | 24.8 | 1.4 | 51.2 | 4.4 | 0.09 |
| e2e_explicit_exists | 24.5 | 3.0 | 23.8 | 2.0 | 48.3 | 5.0 | 0.10 |
| e2e_foldall_merged_outputs | 23.9 | 2.0 | 22.9 | 1.0 | 46.8 | 3.0 | 0.06 |
| e2e_forward_backward_compose | 24.4 | 3.0 | 24.0 | 2.1 | 48.4 | 5.1 | 0.11 |
| e2e_frontier_pooling | 24.5 | 2.6 | 23.7 | 1.7 | 48.2 | 4.3 | 0.09 |
| e2e_idealized_confidence | 23.7 | 2.2 | 23.4 | 1.3 | 47.0 | 3.5 | 0.07 |
| e2e_implication_inversion | 23.7 | 2.3 | 23.1 | 1.3 | 46.8 | 3.6 | 0.08 |
| e2e_implication_premise | 26.1 | 2.6 | 24.8 | 1.7 | 50.9 | 4.3 | 0.08 |
| e2e_inheritance_aggregate_cycle | 25.2 | 2.0 | 24.5 | 1.1 | 49.7 | 3.1 | 0.06 |
| e2e_lifting_merge | 25.9 | 2.3 | 25.2 | 1.4 | 51.1 | 3.7 | 0.07 |
| e2e_logic_config | 26.5 | 2.4 | 26.0 | 1.8 | 52.5 | 4.2 | 0.08 |
| e2e_machine_failure_inversion | 26.3 | 2.7 | 25.0 | 1.7 | 51.3 | 4.4 | 0.09 |
| e2e_math | 26.2 | 2.0 | 25.2 | 1.1 | 51.4 | 3.1 | 0.06 |
| e2e_member_compat | 25.3 | 2.0 | 24.7 | 1.0 | 50.0 | 3.0 | 0.06 |
| e2e_merged_subgoal_rule_application | 25.5 | 2.1 | 25.6 | 1.1 | 51.1 | 3.2 | 0.06 |
| e2e_module_boundaries | 25.9 | 1.9 | 24.8 | 0.8 | 50.7 | 2.7 | 0.05 |
| e2e_nary_conjuction | 25.8 | 1.9 | 26.4 | 0.9 | 52.2 | 2.8 | 0.05 |
| e2e_negated_evidence_merge | 26.4 | 2.0 | 26.3 | 1.0 | 52.7 | 3.0 | 0.06 |
| e2e_negated_facts | 26.2 | 2.0 | 26.8 | 1.2 | 53.0 | 3.2 | 0.06 |
| e2e_numeric_pattern_dist | 26.0 | 2.7 | 25.0 | 1.3 | 50.9 | 4.0 | 0.08 |
| e2e_or_inversion_conditioned_merge | 24.8 | 2.1 | 23.1 | 1.1 | 47.8 | 3.3 | 0.07 |
| e2e_py_acceptance_s10_t2 | 26.1 | 4.4 | 24.2 | 2.3 | 50.3 | 6.8 | 0.13 |
| e2e_py_acceptance_s10_t3 | 26.3 | 4.4 | 24.4 | 2.3 | 50.7 | 6.7 | 0.13 |
| e2e_query_adds | 24.5 | 2.5 | 23.8 | 1.6 | 48.3 | 4.0 | 0.08 |
| e2e_query_compute_in_compound | 24.4 | 2.2 | 22.9 | 1.4 | 47.3 | 3.6 | 0.08 |
| e2e_query_materialize | 24.0 | 2.1 | 23.9 | 1.3 | 47.8 | 3.4 | 0.07 |
| e2e_raveninduction | 25.5 | 2.5 | 24.5 | 1.2 | 50.0 | 3.7 | 0.07 |
| e2e_raveninduction_implication_pettachainer | 26.0 | 2.4 | 25.3 | 1.4 | 51.3 | 3.8 | 0.07 |
| e2e_smokes | 26.2 | 2.3 | 25.3 | 1.3 | 51.6 | 3.5 | 0.07 |
| e2e_test | 25.9 | 2.6 | 25.9 | 1.7 | 51.8 | 4.3 | 0.08 |
| e2e_toothbrush | 25.8 | 2.7 | 25.2 | 1.4 | 51.0 | 4.0 | 0.08 |
| e2e_var_head | 25.2 | 2.1 | 24.8 | 1.0 | 50.0 | 3.1 | 0.06 |
| 1a_base_rate_acceptance_game_pettachainer | 24.8 | 1.7 | 24.6 | 0.8 | 49.4 | 2.4 | 0.05 |
| 1a_deductionrevision | 24.8 | 2.2 | 24.2 | 1.0 | 49.0 | 3.2 | 0.07 |
| 1a_direct | 25.9 | 2.7 | 25.4 | 1.7 | 51.3 | 4.4 | 0.09 |
| 1a_existential_residual | 27.7 | 3.4 | 27.2 | 4.0 | 54.9 | 7.4 | 0.13 |
| 1a_flyingraven | 27.1 | 2.5 | 27.0 | 1.6 | 54.1 | 4.1 | 0.08 |
| 1a_machine_failure_inversion | 27.2 | 2.8 | 26.0 | 1.8 | 53.2 | 4.6 | 0.09 |
| 1a_raveninduction | 23.7 | 2.3 | 23.4 | 1.3 | 47.1 | 3.5 | 0.07 |
| 1a_raveninduction_implication_pettachainer | 24.1 | 2.5 | 23.7 | 1.4 | 47.9 | 3.8 | 0.08 |
| 1a_s0_w2_wmtm | 31.0 | 6.7 | 29.9 | 4.3 | 60.9 | 11.0 | 0.18 |
| 1a_s0_w3_benchgen | 34.8 | 19.8 | 39.4 | 15.9 | 74.2 | 35.7 | 0.48 |
| 1a_smokes | 25.3 | 2.1 | 25.9 | 1.4 | 51.1 | 3.5 | 0.07 |
| 1a_stationops_fold_inverse | 26.9 | 1.9 | 25.8 | 0.8 | 52.8 | 2.8 | 0.05 |
| 1a_toothbrush | 27.2 | 2.5 | 25.6 | 1.4 | 52.8 | 3.9 | 0.07 |
| **all 52 packs (sum of medians)** | | | | | **2657 ms** | **242 ms** | **0.09** |

In the router runs themselves (emit_wall_ms + replay_wall_ms from the P3A_CERT lines, measured by the router around the
whole call at nice 19 while the foreground ran):

| run | packs | P3A (fresh processes) | P3B (long-lived) | median per pack P3A / P3B |
|---|---|---|---|---|
| suite | 39 | 2138 ms | 363 ms | 52 / 8 ms |
| 1a | 13 | 729 ms | 399 ms | 53 / 10 ms |

1a's P3B sum contains w3 at 285 ms. The reader of the runs (22aaa93) was a character loop over w3's 1.7 MB replay file
(254 ms). It was replaced after the runs by a regular-expression tokenizer, which found the same 149 native calls in all
91 replay files of the two runs and takes 15.9 ms on w3 (table above: w3 74.2 ms before, 35.7 ms after). What remains
on w3 is the work itself: 159 certified nodes and the 1.7 MB scan.

### Acceptance 4: the fixtures

| fixture | expected | observed | check that decides |
|---|---|---|---|
| two Hadamards, coherent | (4,0)/4 | **(4,0)/4**: signed merge of the 4 paths ((1,0) (1,1) (1,0) (-1,1)) accepted, equal to MeTTa's exact sum | merge(signed) |
| two Hadamards, measured | (2,2)/4 | **(2,2)/4**: counting merge of the 4 probability configurations accepted | merge(counting) |
| two Hadamards, unsound merges | refused | dedup on the coherent paths REFUSED (it would serve (2,2), the measured answer); the coherent pack declared counting REFUSED, negative weight (it would serve (4,4)) | dedup, merge |
| clean ancilla | accepted | drop CX(a->d), closed use: ACCEPT, (1,0,0,0) = exact | covers (scope) |
| dirty ancilla | refused | the same rewrite with the ancilla from the caller (open use): REFUSED scope:closed:rule:anc-drop (it would serve (1,1,0,0) for (1,0,0,1)); control CX;CX = I (scope any): ACCEPT, exact | covers (scope) |
| Bell vs product of marginals | the equating pass refused | joint distribution required: REFUSED scope-observation:marginals (it would serve (1,1,1,1) for (2,0,0,2)); marginal readout: ACCEPT, marginals (2,2)/4 equal | covers (contract, observation) |
| Godel | accept 2, reject 1 | compile with a measurement: readout-only "drop U" (U = ZXZX = -I) ACCEPT, (1,1)/2 = exact. Compile without one: "drop U" REFUSED, exact U = -I ACCEPT, (-1,-1) = exact. Reuse of the readout rewrite under coherent control: REFUSED scope-observation:readout (it would serve (4,0) for (0,4)). **accept 2, reject 1**; control (not counted): the exact rewrite reused under control is accepted, (0,4) | covers (scope, observation) |
| partial-stream fallback | output = plain | arms d2 and hd2 (the guard fails at entry 2 after 1 accepted entry, marker (partial 1 2)): answers = plain; full-fallback arms d1, hd1 = plain: **PASS** | the v3.2 pln-qi rule |
| checks disabled (mutation) | the fixtures fail | 6 of 13 cases FAIL, each serving its counterfactual (H3, H4, A2, B2, G2 serves (1,1) for (-1,-1), G3) | - |

All 13 cases pass with the checks on (fixtures/quantum/results.txt has every CHECK call and its verdict). The MeTTa
programs print the raw paths and the exact numbers (fixtures/quantum/*.out). Their numerators are the ones the plan
gives. In the partial-stream fixture the arms none, hnone and old differ from plain. Forcing native answers on an open
query misses the derived Bob and Frank, the exporter limit recorded in SP_RESULTS.md (the router sends open queries to
the chainer, pln-qo). "old" is v3.1's gen_lazy, which no longer reads today's proof file (KeyError). P2H's own fixtures
were rerun with the extended p2h_decl: CONTRACT_TEST 2/2, MERGE_TEST 1/1 (the MERGE_REFUSED text is unchanged), and
SCOPE_FIXTURE 3/3 all PASS (fixtures/p2h/results.txt).

### Acceptance 5: suite, 1a, flags off, joint tests

Suite (acceptance/e2e_rep1.*; served_run.sh, RUNS=3, P2F_EDIT=1, P2H, P3A and P3B on, router code 22aaa93):

| gates PASS | VIOLATION | floor | served (kernel-exact) | served outside kernel-exact | routed | routed sum | all 40 | P2H_VERIFY | gen_lazy_inc identity | P3A cert |
|---|---|---|---|---|---|---|---|---|---|---|
| 120/120 | 0 | 1.00x | 55/91 | **0** | 30 files | 2.49x | 1.89x | 39/39 OK | 40/40 SAME | 39/39 ACCEPT |

P3A served 56/91. The difference is the cost gate, not the certificates. explicit_exists (kernel 1.07x) stayed on the
chainer this time, and direct_compound_fact was routed instead. Both certificates were accepted.

1a (acceptance/acc_rep1.*): 13 programs, gates 39/39 PASS, floor 1.00x, sum of medians 3.07x (P3A 3.19x, P2H 3.14x).
FB gate 11/11 PASS (2 chainer-only NA). TV-EQ 14/14 equal. Proof check 19 match, 0 miss. P2H_VERIFY 13/13, gen_lazy_inc
identity 12/12 SAME, P3A 13/13 ACCEPT.

Flags off (flagsoff/; this tree with P2F_EDIT unset, so P2H, P3A and P3B are off, against main 1048a41, cold path, 5
programs, P3A's method plus checkd/P3B in the forbidden-output list): 5/5 SAME with both sides on this task's t_cc. 5/5
SAME with main on P2H's t_cc (the build of 1048a41's tree) and the key normalized.

Joint tests (tests/): kernel/joint 44 tests OK, kernel/joint_bounds 9 tests OK.

### w2 (order item 5): what is missing

bench/sc1/cert/p3b_w2.py runs on the 1a run's s0_w2_wmtm pack. t_cert --all evaluates every node, so the kernel's
skipped nodes get a witness. The emitter certifies all 14 queries. The replay uses --coverage all and --refs served,
because the router serves no w2 query natively and its chainer reference is budget-dependent. With the router's
semantics the replayer rejects at the first X node with an empty child. With --empty-proofs skip (an empty child of X
or R is no proof; an inconsistent V/W inversion needs no premise), 5 of 14 answers certify (q0, q2, q3, q4, q8;
w2/w2_answers.tsv). The other 9 each depend on one of these kernel behaviours:

- M (q5, q7, q9), C (q6, q10) or W (q1, q11, q12) over a child that is an inversion the kernel found inconsistent. The
  kernel's ev() runs modus ponens on the empty node's stored TV (for example M = (0, 0.000518), W = (0, 1e-06)), where
  the chainer has no proof at all.
- q13: an X whose children are all empty. The kernel gives it (0, 0), not "no proof".

Certifying w2 needs the kernel, or the exporter, to propagate emptiness through M, C, V, W and U, and to make X and R
empty when all their proofs are empty. That is a kernel change outside this order, and a candidate next task. The served
w2 answers are not affected: the router sends every w2 query to the chainer.

### Independence (independence/)

- P3A's check on this replayer: its static imports are hashlib, json, os, re, struct, sys and time, all standard
  library, with no dynamic loading.
- A real replay under an audit hook opened only the certificate, its context files and the replay file.
- It shares 0 normalized lines with the kernel, the exporter, p2h_decl.py and sigcache.py, and 0 "other" 8-shingles.
  The shared shingles are tv_formulas.metta arithmetic and Python or format boilerplate, as in P3A.
- Two "other" shingles appeared with the first version of the coverage printer, in a generic list-to-s-expression idiom
  also found in export_kb3.py and sigcache.py. The printer was rewritten in its own form (10c2e52).
- The checker daemon (ckmod.out) loaded p3b_checkd.py and p3a_replay.py and nothing else outside the Python
  installation, apart from Ubuntu's /usr/lib/python3.10/sitecustomize.py. The emitter daemon is a separate process.

### No note-derived content

The diff is code, MeTTa fixtures, a registry, a design doc, logs, counts, hashes and certificates. The fixtures follow
the order and the attached plan, section 3: the numerators (4,0) and (2,2) over 4, clean/dirty ancilla, Bell against the
product of marginals, and Godel's compile-twice test. The circuits (ZXZX = -I, CX controlled by the ancilla) are textbook
gates chosen here. Nothing was read from Ben's notes (scratch/ben-notes).

### Limits

- Coverage reads the replay file the certificate binds. A pln-qi call whose NK the map cannot parse fails closed
  (COVERAGE_MISSING). One map line in the runs has an NK with spaces: implication_premise q9,
  ('contextualFactsKb', 'LOCAL', 'Nil')@q9. That query is not native, so it did not matter here.
- The --coverage all packs (w1/w3/w4, brag) bind coverage to the pack's DAG, since they have no router replay file.
  w4's chainer reference is S1's kernel2 answers (bit-exact to the chainer in S1).
- The fixtures exercise P2H's Python checks (derive, covers, merge, dedup). t_cc's C load check is not exercised: it
  needs a PLN pack. A PLN pack declaring the new signed domain would fail P2H_VERIFY, because the C derivation does not
  know signed, and it would be dropped (the safe direction).
- The coverage reader and the replayer printer changed after the runs (4dd1792, 10c2e52). Every router certificate was
  re-checked with both versions, and the timing table was measured at 10c2e52.
- The suite and 1a were each run once (RUNS=3 rounds).
- No push: the order says none is needed, and this host has no GitHub credentials (P3A's push failed the same way).
