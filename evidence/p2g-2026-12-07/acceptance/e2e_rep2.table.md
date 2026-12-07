| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 1530 | 1100 | 1.39x | PASS PASS PASS | 0 / 3 |
| direct | 645 | 80 | 8.06x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 90 | 70 | 1.29x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1515 | 82 | 18.48x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 581 | 78 | 7.45x | PASS PASS PASS | 1 / 1 |
| foldall_merged_outputs | 448 | 280 | 1.60x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1229 | 626 | 1.96x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 587 | 79 | 7.43x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 355 | 72 | 4.93x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 1039 | 82 | 12.67x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1626 | 1315 | 1.24x | PASS PASS PASS | 1 / 1 |
| logic_config | 661 | 460 | 1.44x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 995 | 250 | 3.98x | PASS PASS PASS | 4 / 4 |
| math | 871 | 148 | 5.89x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 659 | 149 | 4.42x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 106 | 78 | 1.36x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 185 | 77 | 2.40x | PASS PASS PASS | 1 / 1 |
| negated_evidence_merge | 444 | 368 | 1.21x | PASS PASS PASS | 1 / 1 |
| or_inversion_conditioned_merge | 1584 | 1154 | 1.37x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t2 | 5972 | 5300 | 1.13x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 5954 | 5294 | 1.12x | PASS PASS PASS | 1 / 1 |
| query_adds | 430 | 81 | 5.31x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 925 | 254 | 3.64x | PASS PASS PASS | 1 / 1 |
| query_materialize | 349 | 235 | 1.49x | PASS PASS PASS | 3 / 3 |
| raveninduction | 2717 | 75 | 36.23x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 775 | 77 | 10.06x | PASS PASS PASS | 1 / 1 |
| smokes | 13172 | 79 | 166.73x | PASS PASS PASS | 1 / 1 |
| test | 734 | 281 | 2.61x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1239 | 77 | 16.09x | PASS PASS PASS | 1 / 1 |
| var_head | 899 | 671 | 1.34x | PASS PASS PASS | 1 / 1 |

Routed files: 30; sum of median chainer ms 48316, router ms 18972 -> 2.55x
All 40 files (kept files run the chainer): chainer 60673 ms, router 31329 ms -> 1.94x
