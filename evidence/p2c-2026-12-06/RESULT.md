## Summary

The order asked how many of the 91 suite ids that are TV-exact in the exporter and kernel the live 1a router now serves natively. A native answer must carry the exact TV and bound atom with every gate holding, and the order also asked how much faster the router is end to end. Counted from the router's own runs (three timed rounds, then a traced diagnostic run of each served replay file), the router serves **50 of the 91 ids natively**. By gap: P5 12 of 12, P5+P7 1 of 1, P7 4 of 6, P9 3 of 8, and the older forms 30 of 64. P2B ended with 0 P5/P7 ids and no P9 F/U ids served. No id outside the kernel-exact set was served. No wrong answer was served: every file whose replay differed from the plain program in any round went to the chainer. The 1a acceptance holds at the final head: RUNS=3, 39 of 39 gates PASS, fallback gate 11 of 11, proofs 19 of 19, TVEQ 14 of 14, no routed workload under 1.00x, and 3.09x on the sum of medians. With the flags off, the router's offline steps are byte-identical to main. Fast-edit, adversarial and joint-tier tests pass. On the 27 suite files the router now routes, the sum of median wall times is 43.4 s on the chainer against 16.9 s through the router (2.57x). Over all 40 files, kept files included, it is 1.81x.

Of the 41 ids not served, 18 are in files the router keeps on the chainer for cost, because the replay is not faster than the capture. 18 are in five files whose replay printed something the plain program does not. In base_rate_cache, query_materialize, forward_backward_compose and or_inversion, a query answered natively skips a side effect that a later chainer query depends on. forward_incremental_base_rates fails its own assertion on the chainer. The remaining 5 are as follows. Two are in deductionrevision, which has no proof facts, so no native answer is possible. Two are constant-proof queries, which are kept on the chainer by design. One is refused by the closed-query check because its proof form differs. The slowest step is now the cold capture run, about one full chainer run per program version (59.8 s of 76 s of cold time on the 40 files). I propose replacing it by serving the first run's output from the capture itself. Started from cettapack main 1217669 (P2B merged).

Branch hive/t-2026-12-06-cettapack-sc-p2c-live. The evidence commit is d037a4b, and a later commit adds only this push note. origin/main is an ancestor. I could not push the branch: this host has no GitHub credentials, and git push failed with "could not read Username". The order says no push is needed, so the branch is committed locally in wt/p2c. Evidence: evidence/p2c-2026-12-06/ (README.md). Design: docs/p2c-live-router.md.

## What changed (commits on the branch, oldest first)

- be77125, eda84c1, 169df10. Proof forms: J (marginal-proj) and same-source pools, FoldAll element proofs, and one proof per root. tv_order.py knows J. A node that cannot be rendered gets no proof fact and falls back. It no longer gets a placeholder proof.
- be77125. Open-query gate. The capture prints the in-process kernel's list next to the chainer's answers. mk_replay serves an open query natively only if the bound atoms are equal, in order. Otherwise the query stays on the chainer (PREFIX.openq.log).
- af1042a and 3791fb8. Closed-query check, added in this phase. The capture computes what pln-qi would print natively, with the same kernel list, guard, join and unify. It prints that next to the chainer's answers, and the query is served natively only if the two are identical. A kernel TV or proof-form difference now refuses one query instead of failing the whole file. 3791fb8 compares answers with variables numbered per answer, which is how the program prints them.
- 04b9597 and the be77125 0013 delta. The in-process kernel has F, U and J (CETTAPACK_P2C gated). On 215 of 215 suite ids its answers equal pln_kernel3's (identity/kident_load.tsv).
- 9b48cec and e19935c. The C exporter is ported to the P9, P5, P7 and p2c forms. It is byte-equal to export_kb3.py in dag, map and stderr on 96 of 96 comparable corpus files, and on 95 of 95 with K3_P2C=0 and with K3_FOLD_STRAT=0. ASan, UBSan and LSan are clean. In-process export answers equal the Python dag/map answers on 96 of 96. A pair-key hash fix takes w4 from 37 s to 2.9 s. Memory budget: CPX_MAX_MB defaults to 4096; past it the exporter refuses, and the caller falls back. The 0014 patch is refreshed, and cetta-sc1 was rebuilt (sha 40a16c29) and used for every final run.
- be77125, 611cdc7 and a3debe1. gen_lazy quoting fix: a statement inside a quoted proof-fact string is now escaped. Compound-KB queries go to pln-qraw. A KB name followed by a newline no longer loses its @qN snapshot key; before the fix, 4 files fell back on every query.
- 3ca6208 (item 5). Stratified ground_fold. Legacy and stratified exports are byte-identical on 96 of 97 programs (identity/strat.log). The 97th, test_backward_open_query_results, times out in both modes (BOTH_TIMEOUT, f5b0f8d).
- 32de4e1, 99cd55e, 3851799, 9e01b5e and others: router robustness fixes, plus the reasons in the served counter.

## Acceptance

### 1. Live-served ids against kernel-exact ids (91), by gap, each unserved id with its reason

The count comes from bench/sc-cov/p2c_served.py over the live router's RUNS=3 run (e2e/e2e_final.served.tsv and e2e/e2e_final.served.out). An id counts as served only if five conditions hold. (1) Its file passed the gate in every round, with capture EQ, key HIT and no keep marker. (2) A traced diagnostic run of the served replay file printed the plain stdout byte for byte. (3) Its router query is a pln-qi whose kernel lookup returned n > 0. (4) No fallback marker names it. (5) Its statement equals the exporter's statement for that id.

### Gap P9: 8 kernel-exact, 3 served natively

Served: implication_inversion#4, py_acceptance_s10_t2#85, py_acceptance_s10_t3#85.

Not served:

- base_rate_cache#4: file gate FAIL (first differing output line 2: replay 'is no-cache-entry, should (STV 0.6999999999999998 0.0009990009990009992). ❌ ', plain 'is (STV 0.6999999999999998 0.0009990009990009992), should (STV 0.6999999999999998 0.00099...
- base_rate_cache#6: file gate FAIL (first differing output line 2: replay 'is no-cache-entry, should (STV 0.6999999999999998 0.0009990009990009992). ❌ ', plain 'is (STV 0.6999999999999998 0.0009990009990009992), should (STV 0.6999999999999998 0.00099...
- forward_incremental_base_rates#11: file gate FAIL (plain program itself exits non-zero: rc=1)
- forward_incremental_base_rates#55: file gate FAIL (plain program itself exits non-zero: rc=1)
- forward_incremental_base_rates#76: file gate FAIL (plain program itself exits non-zero: rc=1)

### Gap P5: 12 kernel-exact, 12 served natively

Served: frontier_pooling#2, frontier_pooling#3, frontier_pooling#5, frontier_pooling#7, frontier_pooling#13, logic_config#8, logic_config#10, logic_config#14, nary_conjuction#4, query_adds#5, query_adds#9, query_adds#13.

### Gap P5+P7: 1 kernel-exact, 1 served natively

Served: query_compute_in_compound#5.

### Gap P7: 6 kernel-exact, 4 served natively

Served: test#23, test#25, test#33, test#35.

Not served:

- numeric_pattern_dist#16: file kept on chainer after r1: cost (replay+key 389 ms >= capture 386 ms)
- test#37: constant proof term: kept on chainer (pln-qraw)

### Gap base: 64 kernel-exact, 30 served natively

Served: direct#8, direct#9, direct#10, direct_compound_fact#2, existential_residual#10, existential_residual#12, existential_residual#13, existential_residual#17, existential_residual#18, experimental_toothbrush_member#27, foldall_merged_outputs#4, idealized_confidence#15, idealized_confidence#16, inheritance_aggregate_cycle#4, lifting_merge#19, logic_config#17, machine_failure_inversion#6, machine_failure_inversion#7, machine_failure_inversion#15, machine_failure_inversion#16, math#8, merged_subgoal_rule_application#6, module_boundaries#6, query_adds#3, query_adds#4, raveninduction#6, raveninduction_implication_pettachainer#9, smokes#11, toothbrush#27, var_head#8.

Not served:

- base_rate_cache#13: file gate FAIL (first differing output line 2: replay 'is no-cache-entry, should (STV 0.6999999999999998 0.0009990009990009992). ❌ ', plain 'is (STV 0.6999999999999998 0.0009990009990009992), should (STV 0.6999999999999998 0.00099...
- best_first_runtime#11: file kept on chainer after r1: cost (replay+key 1641 ms >= capture 1348 ms)
- deductionrevision#5: file kept on chainer after r1: no native answer possible (no proof facts or no queries)
- deductionrevision#10: file kept on chainer after r1: no native answer possible (no proof facts or no queries)
- evidence_semantics#11: file kept on chainer after r1: cost (replay+key 1193 ms >= capture 1023 ms)
- explicit_exists#4: file kept on chainer after r1: cost (replay+key 2673 ms >= capture 2420 ms)
- explicit_exists#14: file kept on chainer after r1: cost (replay+key 2673 ms >= capture 2420 ms)
- explicit_exists#20: file kept on chainer after r1: cost (replay+key 2673 ms >= capture 2420 ms)
- explicit_exists#42: file kept on chainer after r1: cost (replay+key 2673 ms >= capture 2420 ms)
- explicit_exists#43: file kept on chainer after r1: cost (replay+key 2673 ms >= capture 2420 ms)
- explicit_exists#44: file kept on chainer after r1: cost (replay+key 2673 ms >= capture 2420 ms)
- explicit_exists#47: file kept on chainer after r1: cost (replay+key 2673 ms >= capture 2420 ms)
- explicit_exists#48: file kept on chainer after r1: cost (replay+key 2673 ms >= capture 2420 ms)
- forward_backward_compose#7: file gate FAIL (first differing output line 12: replay 'is (), should (: (by r2 (by r1 a0)) (Goal) (STV 1.0 0.999700089898053)). ❌ ', plain 'is (: (by r2 (by r1 a0)) (Goal) (STV 1.0 0.999700089898053)), should (: (by r2 (by r1 a0)...
- forward_backward_compose#12: file gate FAIL (first differing output line 12: replay 'is (), should (: (by r2 (by r1 a0)) (Goal) (STV 1.0 0.999700089898053)). ❌ ', plain 'is (: (by r2 (by r1 a0)) (Goal) (STV 1.0 0.999700089898053)), should (: (by r2 (by r1 a0)...
- forward_backward_compose#24: file gate FAIL (first differing output line 12: replay 'is (), should (: (by r2 (by r1 a0)) (Goal) (STV 1.0 0.999700089898053)). ❌ ', plain 'is (: (by r2 (by r1 a0)) (Goal) (STV 1.0 0.999700089898053)), should (: (by r2 (by r1 a0)...
- forward_backward_compose#29: file gate FAIL (first differing output line 12: replay 'is (), should (: (by r2 (by r1 a0)) (Goal) (STV 1.0 0.999700089898053)). ❌ ', plain 'is (: (by r2 (by r1 a0)) (Goal) (STV 1.0 0.999700089898053)), should (: (by r2 (by r1 a0)...
- forward_backward_compose#47: file gate FAIL (first differing output line 12: replay 'is (), should (: (by r2 (by r1 a0)) (Goal) (STV 1.0 0.999700089898053)). ❌ ', plain 'is (: (by r2 (by r1 a0)) (Goal) (STV 1.0 0.999700089898053)), should (: (by r2 (by r1 a0)...
- forward_backward_compose#54: file gate FAIL (first differing output line 12: replay 'is (), should (: (by r2 (by r1 a0)) (Goal) (STV 1.0 0.999700089898053)). ❌ ', plain 'is (: (by r2 (by r1 a0)) (Goal) (STV 1.0 0.999700089898053)), should (: (by r2 (by r1 a0)...
- forward_backward_compose#55: file gate FAIL (first differing output line 12: replay 'is (), should (: (by r2 (by r1 a0)) (Goal) (STV 1.0 0.999700089898053)). ❌ ', plain 'is (: (by r2 (by r1 a0)) (Goal) (STV 1.0 0.999700089898053)), should (: (by r2 (by r1 a0)...
- forward_incremental_base_rates#84: file gate FAIL (plain program itself exits non-zero: rc=1)
- implication_premise#6: file kept on chainer after r1: cost (replay+key 1765 ms >= capture 1318 ms)
- implication_premise#14: file kept on chainer after r1: cost (replay+key 1765 ms >= capture 1318 ms)
- implication_premise#17: file kept on chainer after r1: cost (replay+key 1765 ms >= capture 1318 ms)
- implication_premise#28: file kept on chainer after r1: cost (replay+key 1765 ms >= capture 1318 ms)
- implication_premise#29: file kept on chainer after r1: cost (replay+key 1765 ms >= capture 1318 ms)
- math#7: constant proof term: kept on chainer (pln-qraw)
- member_compat#3: file kept on chainer after r1: cost (replay+key 800 ms >= capture 696 ms)
- negated_evidence_merge#9: file kept on chainer after r1: cost (replay+key 447 ms >= capture 435 ms)
- negated_facts#3: closed query refused on capture: proof differs (statement and TV equal)
- or_inversion_conditioned_merge#10: file gate FAIL (first differing output line 2: replay 'is (: (by (bi-forward problemDefinition) (conjunction localPrior dependencyPrior)) (Problem current) (STV 0.52 0.9140621947055227)), should (: (merge/revision (', plain 'is (:...
- query_materialize#4: file gate FAIL (first differing output line 4: replay 'is (), should (: (by r2 (by r1 a0)) (Goal) (STV 1.0 0.999700089898053)). ❌ ', plain 'is (: (by r2 (by r1 a0)) (Goal) (STV 1.0 0.999700089898053)), should (: (by r2 (by r1 a0))...
- query_materialize#10: file gate FAIL (first differing output line 4: replay 'is (), should (: (by r2 (by r1 a0)) (Goal) (STV 1.0 0.999700089898053)). ❌ ', plain 'is (: (by r2 (by r1 a0)) (Goal) (STV 1.0 0.999700089898053)), should (: (by r2 (by r1 a0))...
- query_materialize#11: file gate FAIL (first differing output line 4: replay 'is (), should (: (by r2 (by r1 a0)) (Goal) (STV 1.0 0.999700089898053)). ❌ ', plain 'is (: (by r2 (by r1 a0)) (Goal) (STV 1.0 0.999700089898053)), should (: (by r2 (by r1 a0))...


Open queries in the 40 files: 12 were served after the bound-atom check, and 8 fell back (7 had no kernel answer, 1 had the same bound atoms in a different order; e2e/*.openq.log). Closed queries: 54 were served after the capture check, and the others fell back with logged reasons (e2e/*.closedq.log). The two largest reasons are no kernel answer (64) and a kernel answer without a proof fact (14). Then come TV differs (6), native join or unify empty (6), proof differs (3), answer count differs (2) and not evaluated on capture (3).

### 2. No wrong answers, refusals fall back, 1a acceptance

- Served ids outside the kernel-exact set: 0. No served file's replay differed from plain in any round.
- Five files failed the gate in round 1. In each, the replay's output differed from the plain program, and the cause is listed above. accept.sh then kept all five on the chainer, so the router's answers for them are the chainer's (router about 1.00x).
- 1a acceptance at 3791fb8, cetta 40a16c29, t_cc_p2c (acc/): RUNS=3, 39 of 39 gates PASS. s0_w2_wmtm is chainer-only, and the capture check is EQ on the other 36. Fallback gate 11 of 11 PASS, proof check 19 of 19, TVEQ 14 of 14. No routed workload falls below 1.00x, so the 0.95x floor holds; routed workloads run from 8.07x to 187.8x. Sum of medians: 110.9 s on the chainer against 35.9 s through the router, 3.09x. P2B's acc_pre gave 2.65x. raveninduction_implication now routes at 11.1x because its open-in-implication answer passes the closed check.

### 3. Flags off, fast-edit and joint tier

- With CETTAPACK_P2C=0 and K3_P2C=0, the router's offline steps are byte-identical to main 1217669 on every program. Those steps are export, proof_proto2, gen_lazy and mk_replay. The run at 3791fb8 is in identity/genid_suite3.log and genid_1a3.log. The 13 1a programs are all SAME. 56 of the 58 suite programs are SAME. In the other 2, main and the flags-off branch fail in the same way, and only the Python traceback's file path and line numbers differ. In test_query_adds, proof_proto2 raises KeyError: 10 on a J node, as in main. In test_backward_open_query_results, the export times out, so gen_lazy finds no map. The router falls back on both. The C exporter with K3_P2C=0 equals the Python exporter with K3_P2C=0 (cpx/cmp_env_p2c0.txt).
- Fast-edit: verdicts.tsv has 294 rows (93 covered, 171 not covered, 30 none). It equals P2B-v2's in every column except check_ms (fe/fe_cmp.txt). Adversarial: 14 of 14 pass_verdict (fe/adv.jsonl).
- Joint tier: kernel/joint unittest 41 OK, and kernel/joint_bounds unittest 9 OK (tests/).

### 4. End-to-end wall time on the suite files that now route (RUNS=3 medians, chainer against live router)

| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| direct | 639 | 81 | 7.89x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 86 | 71 | 1.21x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1199 | 75 | 15.99x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 696 | 81 | 8.59x | PASS PASS PASS | 1 / 1 |
| foldall_merged_outputs | 446 | 309 | 1.44x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1143 | 651 | 1.76x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 588 | 81 | 7.26x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 377 | 76 | 4.96x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 997 | 75 | 13.29x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1702 | 1580 | 1.08x | PASS PASS PASS | 1 / 1 |
| logic_config | 707 | 611 | 1.16x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 855 | 83 | 10.30x | PASS PASS PASS | 4 / 4 |
| math | 787 | 151 | 5.21x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 643 | 150 | 4.29x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 93 | 72 | 1.29x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 161 | 74 | 2.18x | PASS PASS PASS | 1 / 1 |
| negated_facts | 554 | 568 | 0.98x | PASS PASS PASS | 0 / 1 |
| py_acceptance_s10_t2 | 5852 | 5327 | 1.10x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 5909 | 5158 | 1.15x | PASS PASS PASS | 1 / 1 |
| query_adds | 398 | 81 | 4.91x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 902 | 281 | 3.21x | PASS PASS PASS | 1 / 1 |
| raveninduction | 2652 | 76 | 34.89x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 747 | 74 | 10.09x | PASS PASS PASS | 1 / 1 |
| smokes | 12625 | 77 | 163.96x | PASS PASS PASS | 1 / 1 |
| test | 748 | 376 | 1.99x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1183 | 81 | 14.60x | PASS PASS PASS | 1 / 1 |
| var_head | 720 | 573 | 1.26x | PASS PASS PASS | 1 / 1 |

Routed files: 27; sum of median chainer ms 43409, router ms 16893 -> 2.57x
All 40 files (kept files run the chainer): chainer 59178 ms, router 32662 ms -> 1.81x

"Router ms" includes the C key check in each round. negated_facts is routed by summ.py's rule at 0.98x. Its one exact id is refused by the closed check, so its routed file serves the compileadd replay only. Per-file medians are in e2e/e2e_final.summ.out.

### 5. Slowest step and proposed replacement

Cold path summed over the 40 suite files (e2e/accept_log.txt COLD lines):

| step | ms |
|---|---|
| capture run | 59,803 |
| C key check on a miss | 6,686 |
| Python export via sigcache (miss) | 3,741 |
| C export inside CeTTa | 939 |
| gen_lazy | 780 |
| mk_replay | 734 |
| proof_proto2 | 617 |

The slowest step is the capture run, 59.8 s of about 76 s. It costs about one full chainer run, the same as the plain program (59.5 s on these files). It is paid once per program version, before the first native answer.

Proposed replacement: capture on the first run. On a key MISS, the router runs the capture program instead of the plain program and prints its expanded stdout as the program's output. The capture's expanded stdout already equals the plain stdout on 39 of 39 e2e files and 12 of 12 1a files, where the 40th e2e file fails on its own. The replay is then built from that run. The cold cost becomes one ordinary run plus about 5 s of offline steps, instead of two chainer runs. A second, smaller step: the in-process C exporter, now byte-identical, can replace the Python export in the key-miss path (2.7 s of Python export time against 0.9 s for C export inside CeTTa). Neither replacement is implemented here.

## Limits

- Side effects. A query answered natively does not run the chainer, so its side effects are lost (a base-rate cache, materialized facts). The file gate catches this; it is the cause in 4 of the 5 gate-FAIL files. A per-query fix would need the router to know which later queries read those effects. That is not attempted.
- The cost rule compares the replay against the capture time, and the capture now also runs the closed-query check, so it is a little slower. On the e2e files capture is 59.8 s against 59.5 s plain, so the effect is small. negated_evidence_merge sits on the cost margin and flipped between runs (served in run 1, kept in run 2). Run 1 is in prerun/run1: 50 of 91 at e19935c, before the variable-numbering fix.
- test_backward_open_query_results cannot be exported in either mode: its grounding grows exponentially. The C exporter now refuses it at the memory budget.
- The C exporter is not used in the router's answer path. Answers come from the Python export loaded into the in-process kernel. The C export is timed (cexport) and is used by the key check.
- a3debe1 swept an intermediate cpx_exp.c into the branch through git commit -a. The finished file is 9b48cec.
- The order says "about 1.5-2 bot-days". This resumed after a worker stall at 20:22Z, and all of it is committed.
