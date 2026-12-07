| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 1476 | 1032 | 1.43x | PASS PASS PASS | 0 / 3 |
| direct | 601 | 75 | 8.01x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 93 | 74 | 1.26x | PASS PASS PASS | 1 / 1 |
| evidence_semantics | 1009 | 1071 | 0.94x | PASS PASS PASS | 0 / 1 |
| existential_residual | 1320 | 75 | 17.60x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 625 | 76 | 8.22x | PASS PASS PASS | 1 / 1 |
| explicit_exists | 2356 | 2256 | 1.04x | PASS PASS PASS | 2 / 8 |
| foldall_merged_outputs | 420 | 283 | 1.48x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1153 | 526 | 2.19x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 597 | 80 | 7.46x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 391 | 73 | 5.36x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 1022 | 76 | 13.45x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1615 | 1295 | 1.25x | PASS PASS PASS | 1 / 1 |
| logic_config | 669 | 447 | 1.50x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 881 | 209 | 4.22x | PASS PASS PASS | 4 / 4 |
| math | 878 | 158 | 5.56x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 614 | 155 | 3.96x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 95 | 74 | 1.28x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 180 | 78 | 2.31x | PASS PASS PASS | 1 / 1 |
| negated_evidence_merge | 421 | 330 | 1.28x | PASS PASS PASS | 1 / 1 |
| negated_facts | 558 | 527 | 1.06x | PASS PASS PASS | 0 / 1 |
| or_inversion_conditioned_merge | 1614 | 1210 | 1.33x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t2 | 6409 | 5394 | 1.19x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 6000 | 5064 | 1.18x | PASS PASS PASS | 1 / 1 |
| query_adds | 407 | 74 | 5.50x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 908 | 270 | 3.36x | PASS PASS PASS | 1 / 1 |
| query_materialize | 320 | 226 | 1.42x | PASS PASS PASS | 3 / 3 |
| raveninduction | 2621 | 74 | 35.42x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 784 | 74 | 10.59x | PASS PASS PASS | 1 / 1 |
| smokes | 12638 | 77 | 164.13x | PASS PASS PASS | 1 / 1 |
| test | 704 | 289 | 2.44x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1218 | 79 | 15.42x | PASS PASS PASS | 1 / 1 |
| var_head | 731 | 577 | 1.27x | PASS PASS PASS | 1 / 1 |

Routed files: 33; sum of median chainer ms 51328, router ms 22378 -> 2.29x
All 40 files (kept files run the chainer): chainer 59391 ms, router 30441 ms -> 1.95x
