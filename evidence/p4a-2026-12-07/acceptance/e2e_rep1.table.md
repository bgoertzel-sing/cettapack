| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 1596 | 1131 | 1.41x | PASS PASS PASS | 0 / 3 |
| direct | 601 | 80 | 7.51x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 100 | 78 | 1.28x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1325 | 87 | 15.23x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 635 | 81 | 7.84x | PASS PASS PASS | 1 / 1 |
| explicit_exists | 2437 | 2883 | 0.85x | PASS PASS PASS | 2 / 8 |
| foldall_merged_outputs | 444 | 286 | 1.55x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1271 | 602 | 2.11x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 533 | 77 | 6.92x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 378 | 73 | 5.18x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 1036 | 76 | 13.63x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1742 | 1456 | 1.20x | PASS PASS PASS | 1 / 1 |
| logic_config | 804 | 533 | 1.51x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 1034 | 240 | 4.31x | PASS PASS PASS | 4 / 4 |
| math | 1134 | 166 | 6.83x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 780 | 168 | 4.64x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 96 | 78 | 1.23x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 181 | 78 | 2.32x | PASS PASS PASS | 1 / 1 |
| or_inversion_conditioned_merge | 1656 | 1282 | 1.29x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 7422 | 6349 | 1.17x | PASS PASS PASS | 1 / 1 |
| query_adds | 462 | 87 | 5.31x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 1097 | 301 | 3.64x | PASS PASS PASS | 1 / 1 |
| query_materialize | 451 | 276 | 1.63x | PASS PASS PASS | 3 / 3 |
| raveninduction | 3190 | 88 | 36.25x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 822 | 81 | 10.15x | PASS PASS PASS | 1 / 1 |
| smokes | 14474 | 84 | 172.31x | PASS PASS PASS | 1 / 1 |
| test | 798 | 350 | 2.28x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1283 | 91 | 14.10x | PASS PASS PASS | 1 / 1 |
| var_head | 791 | 632 | 1.25x | PASS PASS PASS | 1 / 1 |

Routed files: 29; sum of median chainer ms 48573, router ms 17794 -> 2.73x
All 40 files (kept files run the chainer): chainer 66492 ms, router 35713 ms -> 1.86x
