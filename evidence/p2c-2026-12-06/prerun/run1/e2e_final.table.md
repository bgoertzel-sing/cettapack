| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |
|---|---|---|---|---|---|
| direct | 598 | 76 | 7.87x | PASS PASS PASS | 3 / 3 |
| direct_compound_fact | 102 | 74 | 1.38x | PASS PASS PASS | 1 / 1 |
| existential_residual | 1263 | 78 | 16.19x | PASS PASS PASS | 5 / 5 |
| experimental_toothbrush_member | 611 | 76 | 8.04x | PASS PASS PASS | 1 / 1 |
| foldall_merged_outputs | 468 | 311 | 1.50x | PASS PASS PASS | 1 / 1 |
| frontier_pooling | 1124 | 618 | 1.82x | PASS PASS PASS | 5 / 5 |
| idealized_confidence | 564 | 77 | 7.32x | PASS PASS PASS | 2 / 2 |
| implication_inversion | 411 | 92 | 4.47x | PASS PASS PASS | 1 / 1 |
| inheritance_aggregate_cycle | 949 | 71 | 13.37x | PASS PASS PASS | 1 / 1 |
| lifting_merge | 1635 | 1589 | 1.03x | PASS PASS PASS | 1 / 1 |
| logic_config | 697 | 601 | 1.16x | PASS PASS PASS | 4 / 4 |
| machine_failure_inversion | 857 | 77 | 11.13x | PASS PASS PASS | 4 / 4 |
| math | 785 | 155 | 5.06x | PASS PASS PASS | 1 / 2 |
| merged_subgoal_rule_application | 603 | 151 | 3.99x | PASS PASS PASS | 1 / 1 |
| module_boundaries | 92 | 72 | 1.28x | PASS PASS PASS | 1 / 1 |
| nary_conjuction | 163 | 75 | 2.17x | PASS PASS PASS | 1 / 1 |
| negated_evidence_merge | 447 | 448 | 1.00x | PASS PASS PASS | 1 / 1 |
| negated_facts | 560 | 611 | 0.92x | PASS PASS PASS | 0 / 1 |
| py_acceptance_s10_t2 | 5734 | 5286 | 1.08x | PASS PASS PASS | 1 / 1 |
| py_acceptance_s10_t3 | 5760 | 5186 | 1.11x | PASS PASS PASS | 1 / 1 |
| query_adds | 394 | 76 | 5.18x | PASS PASS PASS | 5 / 5 |
| query_compute_in_compound | 877 | 297 | 2.95x | PASS PASS PASS | 1 / 1 |
| raveninduction | 2666 | 72 | 37.03x | PASS PASS PASS | 1 / 1 |
| raveninduction_implication_pettachainer | 782 | 792 | 0.99x | PASS PASS PASS | 0 / 1 |
| smokes | 12133 | 75 | 161.77x | PASS PASS PASS | 1 / 1 |
| test | 827 | 379 | 2.18x | PASS PASS PASS | 4 / 5 |
| toothbrush | 1207 | 81 | 14.90x | PASS PASS PASS | 1 / 1 |
| var_head | 777 | 594 | 1.31x | PASS PASS PASS | 1 / 1 |

Routed files: 28; sum of median chainer ms 43086, router ms 18090 -> 2.38x
All 40 files (kept files run the chainer): chainer 57998 ms, router 33002 ms -> 1.76x
