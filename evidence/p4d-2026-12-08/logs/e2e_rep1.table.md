| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 1616 | 1206 | 1.34x | PASS PASS PASS | 0 / 3 |
| direct | 710 | 87 | 8.16x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 171 | 153 | 1.12x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1412 | 82 | 17.22x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 650 | 87 | 7.47x | PASS PASS PASS | 1 / 1 |
| foldall_merged_outputs | 517 | 342 | 1.51x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1746 | 684 | 2.55x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 633 | 91 | 6.96x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 507 | 134 | 3.78x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 1367 | 98 | 13.95x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1910 | 1691 | 1.13x | PASS PASS PASS | 1 / 1 |
| logic_config | 1087 | 715 | 1.52x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 1402 | 288 | 4.87x | PASS PASS PASS | 4 / 4 |
| math | 1261 | 270 | 4.67x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 751 | 174 | 4.32x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 109 | 88 | 1.24x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 224 | 93 | 2.41x | PASS PASS PASS | 1 / 1 |
| negated_evidence_merge | 483 | 388 | 1.24x | PASS PASS PASS | 1 / 1 |
| or_inversion_conditioned_merge | 1829 | 1331 | 1.37x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 6219 | 6062 | 1.03x | PASS PASS PASS | 1 / 1 |
| query_adds | 414 | 82 | 5.05x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 955 | 287 | 3.33x | PASS PASS PASS | 1 / 1 |
| query_materialize | 364 | 218 | 1.67x | PASS PASS PASS | 3 / 3 |
| raveninduction | 2826 | 78 | 36.23x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 877 | 82 | 10.70x | PASS PASS PASS | 1 / 1 |
| smokes | 13810 | 85 | 162.47x | PASS PASS PASS | 1 / 1 |
| test | 806 | 307 | 2.63x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1751 | 147 | 11.91x | PASS PASS PASS | 1 / 1 |
| var_head | 821 | 736 | 1.12x | PASS PASS PASS | 1 / 1 |

Routed files: 29; sum of median chainer ms 47228, router ms 16086 -> 2.94x
All 40 files (kept files run the chainer): chainer 67945 ms, router 36803 ms -> 1.85x
