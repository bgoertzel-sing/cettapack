| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| base_rate_cache | 1466 | 1065 | 1.38x | PASS PASS PASS | 0 / 3 |
| direct | 636 | 74 | 8.59x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 95 | 73 | 1.30x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1202 | 73 | 16.47x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 605 | 80 | 7.56x | PASS PASS PASS | 1 / 1 |
| foldall_merged_outputs | 458 | 299 | 1.53x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1218 | 592 | 2.06x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 582 | 80 | 7.28x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 362 | 75 | 4.83x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 962 | 75 | 12.83x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1695 | 1259 | 1.35x | PASS PASS PASS | 1 / 1 |
| logic_config | 657 | 423 | 1.55x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 879 | 209 | 4.21x | PASS PASS PASS | 4 / 4 |
| math | 828 | 156 | 5.31x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 601 | 148 | 4.06x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 89 | 71 | 1.25x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 159 | 75 | 2.12x | PASS PASS PASS | 1 / 1 |
| negated_evidence_merge | 421 | 377 | 1.12x | PASS PASS PASS | 1 / 1 |
| or_inversion_conditioned_merge | 1630 | 1100 | 1.48x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t2 | 6004 | 5409 | 1.11x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 6146 | 5468 | 1.12x | PASS PASS PASS | 1 / 1 |
| query_adds | 425 | 79 | 5.38x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 928 | 263 | 3.53x | PASS PASS PASS | 1 / 1 |
| query_materialize | 333 | 232 | 1.44x | PASS PASS PASS | 3 / 3 |
| raveninduction | 2804 | 82 | 34.20x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 808 | 76 | 10.63x | PASS PASS PASS | 1 / 1 |
| smokes | 12296 | 71 | 173.18x | PASS PASS PASS | 1 / 1 |
| test | 707 | 292 | 2.42x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1228 | 81 | 15.16x | PASS PASS PASS | 1 / 1 |
| var_head | 663 | 578 | 1.15x | PASS PASS PASS | 1 / 1 |

Routed files: 30; sum of median chainer ms 46887, router ms 18935 -> 2.48x
All 40 files (kept files run the chainer): chainer 59085 ms, router 31133 ms -> 1.90x
