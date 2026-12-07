| file | repeat 1: state (samples), B/E | repeat 2: state (samples), B/E | same? | p2d rule per repeat | med3 per repeat |
|---|---|---|---|---|---|
| base_rate_cache | routed (3), 1.37x | routed (3), 1.53x | yes | routed routed | routed routed |
| best_first_runtime | chainer (9) | chainer (9) | yes | routed chainer | chainer chainer |
| deductionrevision | chainer (0): before probation (no native answer possible) | chainer (0): before probation (no native answer possible) | yes | - - | - - |
| direct | routed (3), 7.92x | routed (3), 8.56x | yes | routed routed | routed routed |
| direct_compound_fact | routed (3), 1.25x | routed (3), 1.27x | yes | routed routed | routed routed |
| evidence_semantics | chainer (9) | chainer (9) | yes | chainer chainer | chainer routed |
| existential_residual | routed (3), 15.82x | routed (3), 17.44x | yes | routed routed | routed routed |
| experimental_toothbrush_member | routed (3), 7.84x | routed (3), 7.46x | yes | routed routed | routed routed |
| explicit_exists | chainer (9) | routed (5), 1.04x | **NO** | routed routed | routed routed |
| foldall_merged_outputs | routed (3), 1.54x | routed (3), 1.54x | yes | routed routed | routed routed |
| forward_backward_compose | chainer (9) | routed (6), 1.00x | **NO** | chainer routed | chainer routed |
| forward_incremental_base_rates | chainer (0): after cold (cold gate) | chainer (0): after cold (cold gate) | yes | - - | - - |
| frontier_pooling | routed (3), 2.20x | routed (3), 2.29x | yes | routed routed | routed routed |
| idealized_confidence | routed (3), 7.39x | routed (3), 7.29x | yes | routed routed | routed routed |
| implication_inversion | routed (3), 4.49x | routed (3), 5.04x | yes | routed routed | routed routed |
| implication_premise | chainer (9) | chainer (9) | yes | chainer chainer | chainer chainer |
| inheritance_aggregate_cycle | routed (3), 11.89x | routed (3), 12.40x | yes | routed routed | routed routed |
| lifting_merge | routed (3), 1.32x | routed (3), 1.30x | yes | routed routed | routed routed |
| logic_config | routed (3), 1.59x | routed (3), 1.52x | yes | routed routed | routed routed |
| machine_failure_inversion | routed (3), 4.10x | routed (3), 4.07x | yes | routed routed | routed routed |
| math | routed (3), 5.16x | routed (3), 5.37x | yes | routed routed | routed routed |
| member_compat | chainer (9) | chainer (9) | yes | chainer chainer | chainer chainer |
| merged_subgoal_rule_application | routed (3), 4.31x | routed (3), 4.37x | yes | routed routed | routed routed |
| module_boundaries | routed (3), 1.28x | routed (3), 1.26x | yes | routed routed | routed routed |
| nary_conjuction | routed (3), 2.23x | routed (3), 2.28x | yes | routed routed | routed routed |
| negated_evidence_merge | routed (3), 1.37x | routed (3), 1.20x | yes | routed routed | routed routed |
| negated_facts | chainer (9) | chainer (9) | yes | routed chainer | routed chainer |
| numeric_pattern_dist | chainer (9) | chainer (9) | yes | routed chainer | routed chainer |
| or_inversion_conditioned_merge | routed (3), 1.26x | routed (3), 1.26x | yes | routed routed | routed routed |
| py_acceptance_s10_t2 | routed (3), 1.13x | routed (3), 1.11x | yes | routed routed | routed routed |
| py_acceptance_s10_t3 | routed (3), 1.18x | routed (3), 1.16x | yes | routed routed | routed routed |
| query_adds | routed (3), 6.99x | routed (3), 5.62x | yes | routed routed | routed routed |
| query_compute_in_compound | routed (3), 3.18x | routed (3), 3.39x | yes | routed routed | routed routed |
| query_materialize | routed (3), 1.46x | routed (3), 1.52x | yes | routed routed | routed routed |
| raveninduction | routed (3), 35.75x | routed (3), 34.59x | yes | routed routed | routed routed |
| raveninduction_implication_pettachainer | routed (3), 10.72x | routed (3), 10.13x | yes | routed routed | routed routed |
| smokes | routed (3), 161.71x | routed (3), 169.68x | yes | routed routed | routed routed |
| test | routed (3), 2.50x | routed (3), 2.58x | yes | routed routed | routed routed |
| toothbrush | routed (3), 14.29x | routed (3), 15.46x | yes | routed routed | routed routed |
| var_head | routed (3), 1.26x | routed (3), 1.25x | yes | routed routed | routed routed |

Files: 40. Decision differs across repeats: P2E 2 e2e_explicit_exists e2e_forward_backward_compose; P2D single-sample rule 4 e2e_best_first_runtime e2e_forward_backward_compose e2e_negated_facts e2e_numeric_pattern_dist; median of 3 without hysteresis 4 e2e_evidence_semantics e2e_forward_backward_compose e2e_negated_facts e2e_numeric_pattern_dist
Routed files under 1.00x by their round medians: 1 e2e_forward_backward_compose=1.00
