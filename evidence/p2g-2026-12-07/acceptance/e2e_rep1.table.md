| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 2480 | 2012 | 1.23x | PASS PASS PASS | 0 / 3 |
| direct | 820 | 139 | 5.90x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 173 | 124 | 1.40x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1520 | 93 | 16.34x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 1116 | 88 | 12.68x | PASS PASS PASS | 1 / 1 |
| foldall_merged_outputs | 732 | 404 | 1.81x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1620 | 996 | 1.63x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 697 | 117 | 5.96x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 464 | 143 | 3.24x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 1329 | 86 | 15.45x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1961 | 1491 | 1.32x | PASS PASS PASS | 1 / 1 |
| logic_config | 798 | 668 | 1.19x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 1074 | 262 | 4.10x | PASS PASS PASS | 4 / 4 |
| math | 1355 | 195 | 6.95x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 1088 | 250 | 4.35x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 110 | 86 | 1.28x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 317 | 129 | 2.46x | PASS PASS PASS | 1 / 1 |
| negated_evidence_merge | 486 | 651 | 0.75x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 6068 | 5309 | 1.14x | PASS PASS PASS | 1 / 1 |
| query_adds | 517 | 82 | 6.30x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 906 | 265 | 3.42x | PASS PASS PASS | 1 / 1 |
| query_materialize | 349 | 235 | 1.49x | PASS PASS PASS | 3 / 3 |
| raveninduction | 2848 | 77 | 36.99x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 814 | 82 | 9.93x | PASS PASS PASS | 1 / 1 |
| smokes | 12817 | 78 | 164.32x | PASS PASS PASS | 1 / 1 |
| test | 727 | 268 | 2.71x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1172 | 85 | 13.79x | PASS PASS PASS | 1 / 1 |
| var_head | 755 | 569 | 1.33x | PASS PASS PASS | 1 / 1 |

Routed files: 28; sum of median chainer ms 45113, router ms 14984 -> 3.01x
All 40 files (kept files run the chainer): chainer 71038 ms, router 40909 ms -> 1.74x
