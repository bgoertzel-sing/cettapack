| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 1646 | 1187 | 1.39x | PASS PASS PASS | 0 / 3 |
| direct | 668 | 77 | 8.68x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 90 | 73 | 1.23x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1263 | 75 | 16.84x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 675 | 97 | 6.96x | PASS PASS PASS | 1 / 1 |
| foldall_merged_outputs | 494 | 301 | 1.64x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1248 | 604 | 2.07x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 675 | 101 | 6.68x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 371 | 75 | 4.95x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 970 | 75 | 12.93x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1675 | 1382 | 1.21x | PASS PASS PASS | 1 / 1 |
| logic_config | 748 | 464 | 1.61x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 908 | 217 | 4.18x | PASS PASS PASS | 4 / 4 |
| math | 867 | 161 | 5.39x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 671 | 150 | 4.47x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 112 | 79 | 1.42x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 199 | 82 | 2.43x | PASS PASS PASS | 1 / 1 |
| negated_evidence_merge | 445 | 354 | 1.26x | PASS PASS PASS | 1 / 1 |
| or_inversion_conditioned_merge | 1637 | 1100 | 1.49x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t2 | 6373 | 5678 | 1.12x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 5999 | 5155 | 1.16x | PASS PASS PASS | 1 / 1 |
| query_adds | 426 | 77 | 5.53x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 959 | 278 | 3.45x | PASS PASS PASS | 1 / 1 |
| query_materialize | 336 | 234 | 1.44x | PASS PASS PASS | 3 / 3 |
| raveninduction | 2690 | 78 | 34.49x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 760 | 74 | 10.27x | PASS PASS PASS | 1 / 1 |
| smokes | 12951 | 76 | 170.41x | PASS PASS PASS | 1 / 1 |
| test | 757 | 304 | 2.49x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1172 | 74 | 15.84x | PASS PASS PASS | 1 / 1 |
| var_head | 744 | 574 | 1.30x | PASS PASS PASS | 1 / 1 |

Routed files: 30; sum of median chainer ms 48529, router ms 19256 -> 2.52x
All 40 files (kept files run the chainer): chainer 61364 ms, router 32091 ms -> 1.91x
