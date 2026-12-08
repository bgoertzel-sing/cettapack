| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 1437 | 987 | 1.46x | PASS PASS PASS | 0 / 3 |
| direct | 662 | 74 | 8.95x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 90 | 75 | 1.20x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1220 | 77 | 15.84x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 594 | 78 | 7.62x | PASS PASS PASS | 1 / 1 |
| foldall_merged_outputs | 485 | 304 | 1.60x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1161 | 575 | 2.02x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 594 | 88 | 6.75x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 385 | 78 | 4.94x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 967 | 77 | 12.56x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1603 | 1278 | 1.25x | PASS PASS PASS | 1 / 1 |
| logic_config | 664 | 424 | 1.57x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 893 | 217 | 4.12x | PASS PASS PASS | 4 / 4 |
| math | 809 | 148 | 5.47x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 663 | 154 | 4.31x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 95 | 77 | 1.23x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 172 | 74 | 2.32x | PASS PASS PASS | 1 / 1 |
| negated_evidence_merge | 403 | 348 | 1.16x | PASS PASS PASS | 1 / 1 |
| or_inversion_conditioned_merge | 1577 | 1150 | 1.37x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t2 | 6164 | 5174 | 1.19x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 6174 | 5248 | 1.18x | PASS PASS PASS | 1 / 1 |
| query_adds | 411 | 73 | 5.63x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 959 | 273 | 3.51x | PASS PASS PASS | 1 / 1 |
| query_materialize | 307 | 215 | 1.43x | PASS PASS PASS | 3 / 3 |
| raveninduction | 2836 | 82 | 34.59x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 796 | 77 | 10.34x | PASS PASS PASS | 1 / 1 |
| smokes | 12717 | 79 | 160.97x | PASS PASS PASS | 1 / 1 |
| test | 732 | 258 | 2.84x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1193 | 80 | 14.91x | PASS PASS PASS | 1 / 1 |
| var_head | 733 | 555 | 1.32x | PASS PASS PASS | 1 / 1 |

Routed files: 30; sum of median chainer ms 47496, router ms 18397 -> 2.58x
All 40 files (kept files run the chainer): chainer 59450 ms, router 30351 ms -> 1.96x
