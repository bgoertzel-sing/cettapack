| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 1468 | 1070 | 1.37x | PASS PASS PASS | 0 / 3 |
| direct | 594 | 75 | 7.92x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 89 | 71 | 1.25x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1266 | 80 | 15.82x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 643 | 82 | 7.84x | PASS PASS PASS | 1 / 1 |
| foldall_merged_outputs | 455 | 296 | 1.54x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1140 | 519 | 2.20x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 591 | 80 | 7.39x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 328 | 73 | 4.49x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 951 | 80 | 11.89x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1664 | 1260 | 1.32x | PASS PASS PASS | 1 / 1 |
| logic_config | 672 | 422 | 1.59x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 878 | 214 | 4.10x | PASS PASS PASS | 4 / 4 |
| math | 805 | 156 | 5.16x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 638 | 148 | 4.31x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 92 | 72 | 1.28x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 165 | 74 | 2.23x | PASS PASS PASS | 1 / 1 |
| negated_evidence_merge | 479 | 350 | 1.37x | PASS PASS PASS | 1 / 1 |
| or_inversion_conditioned_merge | 1500 | 1189 | 1.26x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t2 | 5889 | 5213 | 1.13x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 5966 | 5044 | 1.18x | PASS PASS PASS | 1 / 1 |
| query_adds | 566 | 81 | 6.99x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 850 | 267 | 3.18x | PASS PASS PASS | 1 / 1 |
| query_materialize | 321 | 220 | 1.46x | PASS PASS PASS | 3 / 3 |
| raveninduction | 2753 | 77 | 35.75x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 793 | 74 | 10.72x | PASS PASS PASS | 1 / 1 |
| smokes | 12452 | 77 | 161.71x | PASS PASS PASS | 1 / 1 |
| test | 693 | 277 | 2.50x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1100 | 77 | 14.29x | PASS PASS PASS | 1 / 1 |
| var_head | 732 | 581 | 1.26x | PASS PASS PASS | 1 / 1 |

Routed files: 30; sum of median chainer ms 46533, router ms 18299 -> 2.54x
All 40 files (kept files run the chainer): chainer 58554 ms, router 30320 ms -> 1.93x
