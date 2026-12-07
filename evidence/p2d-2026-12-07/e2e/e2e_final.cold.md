Cold time on 40 suite files (ms, summed over files)

| step | P2C | P2D |
|---|---|---|
| key/export on a miss | 11246 | 253 |
|   of which python export via sigcache | 3741 | 0 |
|   of which C key check | 6686 | - |
|   of which C export inside CeTTa | 819 | - |
| proof_proto2 | 617 | 653 |
| gen_lazy | 780 | 1403 |
| capture run | 59803 | 67084 |
| mk_replay | 734 | 781 |
| cold gate | 0 | 611 |
| t_cc put | - | 41 |
| sum of steps (P2C: the cold ledger as P2C reported it) | 73180 | 70826 |
| plain run for the miss's own output | 59482 (sequential, P2C round-1 plain) | 65374 (concurrent with the steps above) |
| wall time of the first (cold) run: P2C = plain run + cold steps; P2D = measured | 132662 | 72076 |
| chainer CPU runs on a miss | 2 (plain + capture) | 2 concurrent (P2D_COLD_VERIFY=par) or 1 (struct) |

Item 1 gate per file (COLDGATE: structural check, expanded capture vs the concurrent plain run, what was printed; r1: printed output vs the round-1 plain run)

| file | cold gate | printed output vs round-1 plain |
|---|---|---|
| base_rate_cache | struct=OK plain=EQ printed=capture | EQ |
| best_first_runtime | struct=OK plain=EQ printed=capture | EQ |
| deductionrevision | struct=OK plain=EQ printed=capture | EQ |
| direct | struct=OK plain=EQ printed=capture | EQ |
| direct_compound_fact | struct=OK plain=EQ printed=capture | EQ |
| evidence_semantics | struct=OK plain=EQ printed=capture | EQ |
| existential_residual | struct=OK plain=EQ printed=capture | EQ |
| experimental_toothbrush_member | struct=OK plain=EQ printed=capture | EQ |
| explicit_exists | struct=OK plain=EQ printed=capture | EQ |
| foldall_merged_outputs | struct=OK plain=EQ printed=capture | EQ |
| forward_backward_compose | struct=OK plain=EQ printed=capture | EQ |
| forward_incremental_base_rates | struct=FAIL:capture_rc=1;mk_replay_rc=1;no_expanded_capture plain=DIFF:rc=1/1,line=1 printed=plain | EQ |
| frontier_pooling | struct=OK plain=EQ printed=capture | EQ |
| idealized_confidence | struct=OK plain=EQ printed=capture | EQ |
| implication_inversion | struct=OK plain=EQ printed=capture | EQ |
| implication_premise | struct=OK plain=EQ printed=capture | EQ |
| inheritance_aggregate_cycle | struct=OK plain=EQ printed=capture | EQ |
| lifting_merge | struct=OK plain=EQ printed=capture | EQ |
| logic_config | struct=OK plain=EQ printed=capture | EQ |
| machine_failure_inversion | struct=OK plain=EQ printed=capture | EQ |
| math | struct=OK plain=EQ printed=capture | EQ |
| member_compat | struct=OK plain=EQ printed=capture | EQ |
| merged_subgoal_rule_application | struct=OK plain=EQ printed=capture | EQ |
| module_boundaries | struct=OK plain=EQ printed=capture | EQ |
| nary_conjuction | struct=OK plain=EQ printed=capture | EQ |
| negated_evidence_merge | struct=OK plain=EQ printed=capture | EQ |
| negated_facts | struct=OK plain=EQ printed=capture | EQ |
| numeric_pattern_dist | struct=OK plain=EQ printed=capture | EQ |
| or_inversion_conditioned_merge | struct=OK plain=EQ printed=capture | EQ |
| py_acceptance_s10_t2 | struct=OK plain=EQ printed=capture | EQ |
| py_acceptance_s10_t3 | struct=OK plain=EQ printed=capture | EQ |
| query_adds | struct=OK plain=EQ printed=capture | EQ |
| query_compute_in_compound | struct=OK plain=EQ printed=capture | EQ |
| query_materialize | struct=OK plain=EQ printed=capture | EQ |
| raveninduction | struct=OK plain=EQ printed=capture | EQ |
| raveninduction_implication_pettachainer | struct=OK plain=EQ printed=capture | EQ |
| smokes | struct=OK plain=EQ printed=capture | EQ |
| test | struct=OK plain=EQ printed=capture | EQ |
| toothbrush | struct=OK plain=EQ printed=capture | EQ |
| var_head | struct=OK plain=EQ printed=capture | EQ |
