| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 1544 | 1142 | 1.35x | PASS PASS PASS | 0 / 3 |
| direct | 612 | 77 | 7.95x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 104 | 74 | 1.41x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1369 | 81 | 16.90x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 652 | 75 | 8.69x | PASS PASS PASS | 1 / 1 |
| foldall_merged_outputs | 458 | 304 | 1.51x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1144 | 548 | 2.09x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 577 | 78 | 7.40x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 348 | 75 | 4.64x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 1001 | 79 | 12.67x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1750 | 1352 | 1.29x | PASS PASS PASS | 1 / 1 |
| logic_config | 706 | 450 | 1.57x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 917 | 215 | 4.27x | PASS PASS PASS | 4 / 4 |
| math | 937 | 149 | 6.29x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 686 | 150 | 4.57x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 98 | 78 | 1.26x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 174 | 77 | 2.26x | PASS PASS PASS | 1 / 1 |
| negated_evidence_merge | 412 | 355 | 1.16x | PASS PASS PASS | 1 / 1 |
| or_inversion_conditioned_merge | 1595 | 1114 | 1.43x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t2 | 6889 | 5399 | 1.28x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 6242 | 5449 | 1.15x | PASS PASS PASS | 1 / 1 |
| query_adds | 396 | 76 | 5.21x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 879 | 274 | 3.21x | PASS PASS PASS | 1 / 1 |
| query_materialize | 333 | 222 | 1.50x | PASS PASS PASS | 3 / 3 |
| raveninduction | 2864 | 76 | 37.68x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 776 | 77 | 10.08x | PASS PASS PASS | 1 / 1 |
| smokes | 12594 | 76 | 165.71x | PASS PASS PASS | 1 / 1 |
| test | 717 | 296 | 2.42x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1170 | 80 | 14.62x | PASS PASS PASS | 1 / 1 |
| var_head | 738 | 576 | 1.28x | PASS PASS PASS | 1 / 1 |

Routed files: 30; sum of median chainer ms 48682, router ms 19074 -> 2.55x
All 40 files (kept files run the chainer): chainer 61273 ms, router 31665 ms -> 1.94x
