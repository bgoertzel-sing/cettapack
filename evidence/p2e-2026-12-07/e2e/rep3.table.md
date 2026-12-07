| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 1484 | 1037 | 1.43x | PASS PASS PASS | 0 / 3 |
| direct | 619 | 74 | 8.36x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 100 | 76 | 1.32x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1245 | 78 | 15.96x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 584 | 78 | 7.49x | PASS PASS PASS | 1 / 1 |
| foldall_merged_outputs | 416 | 276 | 1.51x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1155 | 554 | 2.08x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 579 | 82 | 7.06x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 393 | 78 | 5.04x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 972 | 75 | 12.96x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1710 | 1296 | 1.32x | PASS PASS PASS | 1 / 1 |
| logic_config | 691 | 452 | 1.53x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 917 | 215 | 4.27x | PASS PASS PASS | 4 / 4 |
| math | 850 | 149 | 5.70x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 639 | 156 | 4.10x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 88 | 69 | 1.28x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 161 | 70 | 2.30x | PASS PASS PASS | 1 / 1 |
| negated_evidence_merge | 427 | 364 | 1.17x | PASS PASS PASS | 1 / 1 |
| or_inversion_conditioned_merge | 1551 | 1178 | 1.32x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t2 | 6053 | 5323 | 1.14x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 5843 | 5296 | 1.10x | PASS PASS PASS | 1 / 1 |
| query_adds | 398 | 74 | 5.38x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 940 | 264 | 3.56x | PASS PASS PASS | 1 / 1 |
| query_materialize | 346 | 226 | 1.53x | PASS PASS PASS | 3 / 3 |
| raveninduction | 2893 | 79 | 36.62x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 1154 | 90 | 12.82x | PASS PASS PASS | 1 / 1 |
| smokes | 12487 | 80 | 156.09x | PASS PASS PASS | 1 / 1 |
| test | 725 | 255 | 2.84x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1256 | 78 | 16.10x | PASS PASS PASS | 1 / 1 |
| var_head | 712 | 589 | 1.21x | PASS PASS PASS | 1 / 1 |

Routed files: 30; sum of median chainer ms 47388, router ms 18711 -> 2.53x
All 40 files (kept files run the chainer): chainer 59317 ms, router 30640 ms -> 1.94x
