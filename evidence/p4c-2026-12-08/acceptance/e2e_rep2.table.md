| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 1521 | 1110 | 1.37x | PASS PASS PASS | 0 / 3 |
| direct | 667 | 80 | 8.34x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 96 | 74 | 1.30x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1310 | 79 | 16.58x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 615 | 81 | 7.59x | PASS PASS PASS | 1 / 1 |
| foldall_merged_outputs | 541 | 330 | 1.64x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1239 | 613 | 2.02x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 721 | 82 | 8.79x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 361 | 80 | 4.51x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 1036 | 83 | 12.48x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1785 | 1345 | 1.33x | PASS PASS PASS | 1 / 1 |
| logic_config | 821 | 532 | 1.54x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 1060 | 234 | 4.53x | PASS PASS PASS | 4 / 4 |
| math | 946 | 184 | 5.14x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 776 | 177 | 4.38x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 101 | 81 | 1.25x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 174 | 77 | 2.26x | PASS PASS PASS | 1 / 1 |
| negated_evidence_merge | 477 | 352 | 1.36x | PASS PASS PASS | 1 / 1 |
| or_inversion_conditioned_merge | 1622 | 1218 | 1.33x | PASS PASS PASS | 1 / 1 |
| query_adds | 431 | 80 | 5.39x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 922 | 246 | 3.75x | PASS PASS PASS | 1 / 1 |
| query_materialize | 329 | 217 | 1.52x | PASS PASS PASS | 3 / 3 |
| raveninduction | 2713 | 77 | 35.23x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 781 | 82 | 9.52x | PASS PASS PASS | 1 / 1 |
| smokes | 14183 | 78 | 181.83x | PASS PASS PASS | 1 / 1 |
| test | 721 | 275 | 2.62x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1209 | 84 | 14.39x | PASS PASS PASS | 1 / 1 |
| var_head | 800 | 623 | 1.28x | PASS PASS PASS | 1 / 1 |

Routed files: 28; sum of median chainer ms 37958, router ms 8574 -> 4.43x
All 40 files (kept files run the chainer): chainer 63289 ms, router 33905 ms -> 1.87x
