| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 1587 | 1090 | 1.46x | PASS PASS PASS | 0 / 3 |
| direct | 602 | 72 | 8.36x | PASS PASS PASS | 3 / 3 |
| existential_residual | 1306 | 78 | 16.74x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 636 | 82 | 7.76x | PASS PASS PASS | 1 / 1 |
| explicit_exists | 2459 | 2348 | 1.05x | PASS PASS PASS | 2 / 8 |
| foldall_merged_outputs | 525 | 328 | 1.60x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1228 | 570 | 2.15x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 557 | 79 | 7.05x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 367 | 75 | 4.89x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 958 | 75 | 12.77x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1656 | 1297 | 1.28x | PASS PASS PASS | 1 / 1 |
| logic_config | 696 | 468 | 1.49x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 931 | 213 | 4.37x | PASS PASS PASS | 4 / 4 |
| math | 905 | 166 | 5.45x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 624 | 145 | 4.30x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 94 | 77 | 1.22x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 181 | 76 | 2.38x | PASS PASS PASS | 1 / 1 |
| negated_evidence_merge | 431 | 340 | 1.27x | PASS PASS PASS | 1 / 1 |
| or_inversion_conditioned_merge | 1910 | 1310 | 1.46x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t2 | 6176 | 5322 | 1.16x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 6001 | 5359 | 1.12x | PASS PASS PASS | 1 / 1 |
| query_adds | 419 | 79 | 5.30x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 953 | 245 | 3.89x | PASS PASS PASS | 1 / 1 |
| query_materialize | 328 | 218 | 1.50x | PASS PASS PASS | 3 / 3 |
| raveninduction | 2715 | 82 | 33.11x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 870 | 82 | 10.61x | PASS PASS PASS | 1 / 1 |
| smokes | 13032 | 76 | 171.47x | PASS PASS PASS | 1 / 1 |
| test | 712 | 291 | 2.45x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1222 | 74 | 16.51x | PASS PASS PASS | 1 / 1 |
| var_head | 783 | 602 | 1.30x | PASS PASS PASS | 1 / 1 |

Routed files: 30; sum of median chainer ms 50864, router ms 21319 -> 2.39x
All 40 files (kept files run the chainer): chainer 60945 ms, router 31400 ms -> 1.94x
