| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 1406 | 1097 | 1.28x | PASS PASS PASS | 0 / 3 |
| direct | 606 | 76 | 7.97x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 101 | 73 | 1.38x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1291 | 78 | 16.55x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 649 | 82 | 7.91x | PASS PASS PASS | 1 / 1 |
| foldall_merged_outputs | 439 | 301 | 1.46x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1346 | 650 | 2.07x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 704 | 93 | 7.57x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 424 | 86 | 4.93x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 1045 | 79 | 13.23x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1911 | 1501 | 1.27x | PASS PASS PASS | 1 / 1 |
| logic_config | 880 | 513 | 1.72x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 1023 | 240 | 4.26x | PASS PASS PASS | 4 / 4 |
| math | 896 | 173 | 5.18x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 641 | 153 | 4.19x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 99 | 75 | 1.32x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 172 | 75 | 2.29x | PASS PASS PASS | 1 / 1 |
| or_inversion_conditioned_merge | 1815 | 1593 | 1.14x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t2 | 6268 | 5292 | 1.18x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 6915 | 5748 | 1.20x | PASS PASS PASS | 1 / 1 |
| query_adds | 411 | 78 | 5.27x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 1037 | 295 | 3.52x | PASS PASS PASS | 1 / 1 |
| query_materialize | 302 | 205 | 1.47x | PASS PASS PASS | 3 / 3 |
| raveninduction | 2697 | 79 | 34.14x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 756 | 76 | 9.95x | PASS PASS PASS | 1 / 1 |
| smokes | 12751 | 78 | 163.47x | PASS PASS PASS | 1 / 1 |
| test | 759 | 291 | 2.61x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1168 | 80 | 14.60x | PASS PASS PASS | 1 / 1 |
| var_head | 725 | 601 | 1.21x | PASS PASS PASS | 1 / 1 |

Routed files: 29; sum of median chainer ms 49237, router ms 19761 -> 2.49x
All 40 files (kept files run the chainer): chainer 62528 ms, router 33052 ms -> 1.89x
