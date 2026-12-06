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
