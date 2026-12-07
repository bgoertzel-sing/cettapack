| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 1465 | 1091 | 1.34x | PASS PASS PASS | 0 / 3 |
| direct | 623 | 74 | 8.42x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 93 | 71 | 1.31x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1276 | 72 | 17.72x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 608 | 76 | 8.00x | PASS PASS PASS | 1 / 1 |
| foldall_merged_outputs | 444 | 281 | 1.58x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1119 | 523 | 2.14x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 554 | 76 | 7.29x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 381 | 75 | 5.08x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 930 | 78 | 11.92x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1615 | 1250 | 1.29x | PASS PASS PASS | 1 / 1 |
| logic_config | 692 | 453 | 1.53x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 905 | 218 | 4.15x | PASS PASS PASS | 4 / 4 |
| math | 863 | 150 | 5.75x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 605 | 149 | 4.06x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 88 | 72 | 1.22x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 168 | 74 | 2.27x | PASS PASS PASS | 1 / 1 |
| negated_evidence_merge | 439 | 346 | 1.27x | PASS PASS PASS | 1 / 1 |
| or_inversion_conditioned_merge | 1616 | 1156 | 1.40x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t2 | 5850 | 5337 | 1.10x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 5875 | 5577 | 1.05x | PASS PASS PASS | 1 / 1 |
| query_adds | 407 | 73 | 5.58x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 865 | 265 | 3.26x | PASS PASS PASS | 1 / 1 |
| query_materialize | 340 | 231 | 1.47x | PASS PASS PASS | 3 / 3 |
| raveninduction | 2885 | 76 | 37.96x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 800 | 76 | 10.53x | PASS PASS PASS | 1 / 1 |
| smokes | 12713 | 75 | 169.51x | PASS PASS PASS | 1 / 1 |
| test | 753 | 284 | 2.65x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1192 | 77 | 15.48x | PASS PASS PASS | 1 / 1 |
| var_head | 719 | 522 | 1.38x | PASS PASS PASS | 1 / 1 |

Routed files: 30; sum of median chainer ms 46883, router ms 18878 -> 2.48x
All 40 files (kept files run the chainer): chainer 58950 ms, router 30945 ms -> 1.90x
