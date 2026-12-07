| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 1480 | 1099 | 1.35x | PASS PASS PASS | 0 / 3 |
| direct | 604 | 78 | 7.74x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 93 | 75 | 1.24x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1311 | 82 | 15.99x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 659 | 79 | 8.34x | PASS PASS PASS | 1 / 1 |
| explicit_exists | 2355 | 2261 | 1.04x | PASS PASS PASS | 2 / 8 |
| foldall_merged_outputs | 483 | 305 | 1.58x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1180 | 582 | 2.03x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 571 | 85 | 6.72x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 390 | 78 | 5.00x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 976 | 85 | 11.48x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1723 | 1243 | 1.39x | PASS PASS PASS | 1 / 1 |
| logic_config | 685 | 437 | 1.57x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 917 | 213 | 4.31x | PASS PASS PASS | 4 / 4 |
| math | 862 | 157 | 5.49x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 638 | 150 | 4.25x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 120 | 86 | 1.40x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 171 | 75 | 2.28x | PASS PASS PASS | 1 / 1 |
| negated_evidence_merge | 412 | 369 | 1.12x | PASS PASS PASS | 1 / 1 |
| or_inversion_conditioned_merge | 1667 | 1138 | 1.46x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t2 | 6126 | 5494 | 1.12x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 6007 | 5250 | 1.14x | PASS PASS PASS | 1 / 1 |
| query_adds | 413 | 80 | 5.16x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 948 | 275 | 3.45x | PASS PASS PASS | 1 / 1 |
| query_materialize | 329 | 224 | 1.47x | PASS PASS PASS | 3 / 3 |
| raveninduction | 2797 | 77 | 36.32x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 760 | 81 | 9.38x | PASS PASS PASS | 1 / 1 |
| smokes | 12809 | 79 | 162.14x | PASS PASS PASS | 1 / 1 |
| test | 701 | 279 | 2.51x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1144 | 78 | 14.67x | PASS PASS PASS | 1 / 1 |
| var_head | 776 | 590 | 1.32x | PASS PASS PASS | 1 / 1 |

Routed files: 31; sum of median chainer ms 50107, router ms 21184 -> 2.37x
All 40 files (kept files run the chainer): chainer 59994 ms, router 31071 ms -> 1.93x
