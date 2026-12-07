| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 1767 | 1157 | 1.53x | PASS PASS PASS | 0 / 3 |
| direct | 702 | 82 | 8.56x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 100 | 79 | 1.27x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1308 | 75 | 17.44x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 619 | 83 | 7.46x | PASS PASS PASS | 1 / 1 |
| explicit_exists | 2394 | 2306 | 1.04x | PASS PASS PASS | 2 / 8 |
| foldall_merged_outputs | 443 | 288 | 1.54x | PASS PASS PASS | 1 / 1 |
| forward_backward_compose | 1784 | 1787 | 1.00x | PASS PASS PASS | 1 / 7 |
| frontier_pooling | 1223 | 534 | 2.29x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 569 | 78 | 7.29x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 358 | 71 | 5.04x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 930 | 75 | 12.40x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1648 | 1270 | 1.30x | PASS PASS PASS | 1 / 1 |
| logic_config | 698 | 460 | 1.52x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 854 | 210 | 4.07x | PASS PASS PASS | 4 / 4 |
| math | 816 | 152 | 5.37x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 638 | 146 | 4.37x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 93 | 74 | 1.26x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 178 | 78 | 2.28x | PASS PASS PASS | 1 / 1 |
| negated_evidence_merge | 409 | 341 | 1.20x | PASS PASS PASS | 1 / 1 |
| or_inversion_conditioned_merge | 1533 | 1214 | 1.26x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t2 | 5941 | 5373 | 1.11x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 5953 | 5142 | 1.16x | PASS PASS PASS | 1 / 1 |
| query_adds | 416 | 74 | 5.62x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 920 | 271 | 3.39x | PASS PASS PASS | 1 / 1 |
| query_materialize | 341 | 225 | 1.52x | PASS PASS PASS | 3 / 3 |
| raveninduction | 2629 | 76 | 34.59x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 780 | 77 | 10.13x | PASS PASS PASS | 1 / 1 |
| smokes | 13744 | 81 | 169.68x | PASS PASS PASS | 1 / 1 |
| test | 716 | 277 | 2.58x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1237 | 80 | 15.46x | PASS PASS PASS | 1 / 1 |
| var_head | 689 | 553 | 1.25x | PASS PASS PASS | 1 / 1 |

Routed files: 32; sum of median chainer ms 52430, router ms 22789 -> 2.30x
All 40 files (kept files run the chainer): chainer 60362 ms, router 30721 ms -> 1.96x
