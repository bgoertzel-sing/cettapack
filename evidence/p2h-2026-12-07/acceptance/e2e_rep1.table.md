| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 1520 | 1033 | 1.47x | PASS PASS PASS | 0 / 3 |
| direct | 659 | 73 | 9.03x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 96 | 81 | 1.19x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1339 | 77 | 17.39x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 626 | 81 | 7.73x | PASS PASS PASS | 1 / 1 |
| foldall_merged_outputs | 476 | 296 | 1.61x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1189 | 571 | 2.08x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 545 | 79 | 6.90x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 393 | 77 | 5.10x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 958 | 75 | 12.77x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1731 | 1302 | 1.33x | PASS PASS PASS | 1 / 1 |
| logic_config | 689 | 470 | 1.47x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 890 | 214 | 4.16x | PASS PASS PASS | 4 / 4 |
| math | 821 | 158 | 5.20x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 625 | 147 | 4.25x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 97 | 77 | 1.26x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 167 | 78 | 2.14x | PASS PASS PASS | 1 / 1 |
| negated_evidence_merge | 426 | 368 | 1.16x | PASS PASS PASS | 1 / 1 |
| or_inversion_conditioned_merge | 1603 | 1101 | 1.46x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t2 | 6100 | 5329 | 1.14x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 6194 | 5339 | 1.16x | PASS PASS PASS | 1 / 1 |
| query_adds | 391 | 74 | 5.28x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 899 | 265 | 3.39x | PASS PASS PASS | 1 / 1 |
| query_materialize | 311 | 215 | 1.45x | PASS PASS PASS | 3 / 3 |
| raveninduction | 3669 | 82 | 44.74x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 799 | 76 | 10.51x | PASS PASS PASS | 1 / 1 |
| smokes | 12603 | 92 | 136.99x | PASS PASS PASS | 1 / 1 |
| test | 739 | 282 | 2.62x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1393 | 88 | 15.83x | PASS PASS PASS | 1 / 1 |

Routed files: 29; sum of median chainer ms 47948, router ms 18200 -> 2.63x
All 40 files (kept files run the chainer): chainer 61166 ms, router 31418 ms -> 1.95x
