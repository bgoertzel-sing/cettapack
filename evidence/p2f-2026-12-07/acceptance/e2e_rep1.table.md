| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 1479 | 1022 | 1.45x | PASS PASS PASS | 0 / 3 |
| direct | 629 | 75 | 8.39x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 94 | 75 | 1.25x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1268 | 72 | 17.61x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 638 | 74 | 8.62x | PASS PASS PASS | 1 / 1 |
| explicit_exists | 2462 | 2258 | 1.09x | PASS PASS PASS | 2 / 8 |
| foldall_merged_outputs | 443 | 301 | 1.47x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1126 | 528 | 2.13x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 598 | 84 | 7.12x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 341 | 72 | 4.74x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 983 | 79 | 12.44x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1652 | 1228 | 1.35x | PASS PASS PASS | 1 / 1 |
| logic_config | 673 | 451 | 1.49x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 930 | 218 | 4.27x | PASS PASS PASS | 4 / 4 |
| math | 843 | 158 | 5.34x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 636 | 143 | 4.45x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 93 | 72 | 1.29x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 175 | 74 | 2.36x | PASS PASS PASS | 1 / 1 |
| negated_evidence_merge | 398 | 341 | 1.17x | PASS PASS PASS | 1 / 1 |
| or_inversion_conditioned_merge | 1587 | 1138 | 1.39x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t2 | 5833 | 5213 | 1.12x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 5847 | 5356 | 1.09x | PASS PASS PASS | 1 / 1 |
| query_adds | 411 | 75 | 5.48x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 877 | 264 | 3.32x | PASS PASS PASS | 1 / 1 |
| query_materialize | 348 | 239 | 1.46x | PASS PASS PASS | 3 / 3 |
| raveninduction | 2651 | 77 | 34.43x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 828 | 80 | 10.35x | PASS PASS PASS | 1 / 1 |
| smokes | 12318 | 75 | 164.24x | PASS PASS PASS | 1 / 1 |
| test | 713 | 266 | 2.68x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1163 | 83 | 14.01x | PASS PASS PASS | 1 / 1 |
| var_head | 764 | 539 | 1.42x | PASS PASS PASS | 1 / 1 |

Routed files: 31; sum of median chainer ms 48801, router ms 20730 -> 2.35x
All 40 files (kept files run the chainer): chainer 58335 ms, router 30264 ms -> 1.93x
