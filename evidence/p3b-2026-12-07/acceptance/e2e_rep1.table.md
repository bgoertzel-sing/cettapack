| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 1554 | 1098 | 1.42x | PASS PASS PASS | 0 / 3 |
| direct | 620 | 78 | 7.95x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 99 | 76 | 1.30x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1340 | 74 | 18.11x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 576 | 79 | 7.29x | PASS PASS PASS | 1 / 1 |
| foldall_merged_outputs | 479 | 310 | 1.55x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1226 | 608 | 2.02x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 604 | 79 | 7.65x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 390 | 77 | 5.06x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 1041 | 78 | 13.35x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1641 | 1340 | 1.22x | PASS PASS PASS | 1 / 1 |
| logic_config | 643 | 463 | 1.39x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 964 | 228 | 4.23x | PASS PASS PASS | 4 / 4 |
| math | 847 | 159 | 5.33x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 660 | 154 | 4.29x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 97 | 73 | 1.33x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 169 | 73 | 2.32x | PASS PASS PASS | 1 / 1 |
| negated_evidence_merge | 460 | 371 | 1.24x | PASS PASS PASS | 1 / 1 |
| or_inversion_conditioned_merge | 1663 | 1237 | 1.34x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t2 | 5995 | 5271 | 1.14x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 5837 | 5334 | 1.09x | PASS PASS PASS | 1 / 1 |
| query_adds | 412 | 77 | 5.35x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 879 | 261 | 3.37x | PASS PASS PASS | 1 / 1 |
| query_materialize | 335 | 221 | 1.52x | PASS PASS PASS | 3 / 3 |
| raveninduction | 2672 | 76 | 35.16x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 810 | 76 | 10.66x | PASS PASS PASS | 1 / 1 |
| smokes | 12726 | 82 | 155.20x | PASS PASS PASS | 1 / 1 |
| test | 733 | 295 | 2.48x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1072 | 80 | 13.40x | PASS PASS PASS | 1 / 1 |
| var_head | 760 | 573 | 1.33x | PASS PASS PASS | 1 / 1 |

Routed files: 30; sum of median chainer ms 47304, router ms 19001 -> 2.49x
All 40 files (kept files run the chainer): chainer 59928 ms, router 31625 ms -> 1.89x
