| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 1531 | 1023 | 1.50x | PASS PASS PASS | 0 / 3 |
| direct | 652 | 77 | 8.47x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 93 | 73 | 1.27x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1326 | 96 | 13.81x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 641 | 84 | 7.63x | PASS PASS PASS | 1 / 1 |
| explicit_exists | 2507 | 2384 | 1.05x | PASS PASS PASS | 2 / 8 |
| foldall_merged_outputs | 483 | 301 | 1.60x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1397 | 627 | 2.23x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 695 | 97 | 7.16x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 407 | 79 | 5.15x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 1003 | 77 | 13.03x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1668 | 1294 | 1.29x | PASS PASS PASS | 1 / 1 |
| logic_config | 708 | 452 | 1.57x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 893 | 234 | 3.82x | PASS PASS PASS | 4 / 4 |
| math | 850 | 159 | 5.35x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 621 | 152 | 4.09x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 92 | 71 | 1.30x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 165 | 72 | 2.29x | PASS PASS PASS | 1 / 1 |
| negated_evidence_merge | 460 | 339 | 1.36x | PASS PASS PASS | 1 / 1 |
| or_inversion_conditioned_merge | 1689 | 1130 | 1.49x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t2 | 6805 | 5746 | 1.18x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 6868 | 5798 | 1.18x | PASS PASS PASS | 1 / 1 |
| query_adds | 442 | 86 | 5.14x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 1005 | 303 | 3.32x | PASS PASS PASS | 1 / 1 |
| query_materialize | 359 | 239 | 1.50x | PASS PASS PASS | 3 / 3 |
| raveninduction | 2939 | 85 | 34.58x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 861 | 83 | 10.37x | PASS PASS PASS | 1 / 1 |
| smokes | 14424 | 90 | 160.27x | PASS PASS PASS | 1 / 1 |
| test | 803 | 301 | 2.67x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1287 | 84 | 15.32x | PASS PASS PASS | 1 / 1 |
| var_head | 813 | 616 | 1.32x | PASS PASS PASS | 1 / 1 |

Routed files: 31; sum of median chainer ms 54487, router ms 22252 -> 2.45x
All 40 files (kept files run the chainer): chainer 64628 ms, router 32393 ms -> 2.00x
