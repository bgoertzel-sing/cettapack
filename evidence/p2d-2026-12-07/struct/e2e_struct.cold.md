Cold time on 40 suite files (ms, summed over files)

| step | P2C | P2D |
|---|---|---|
| key/export on a miss | 11246 | 241 |
|   of which python export via sigcache | 3741 | 0 |
|   of which C key check | 6686 | - |
|   of which C export inside CeTTa | 819 | - |
| proof_proto2 | 617 | 670 |
| gen_lazy | 780 | 1424 |
| capture run | 59803 | 68486 |
| mk_replay | 734 | 875 |
| cold gate | 0 | 664 |
| t_cc put | - | 41 |
| sum of steps (P2C: the cold ledger as P2C reported it) | 73180 | 72401 |
| plain run for the miss's own output | 59482 (sequential, P2C round-1 plain) | 489 (concurrent with the steps above) |
| wall time of the first (cold) run: P2C = plain run + cold steps; P2D = measured | 132662 | 73857 |
| chainer CPU runs on a miss | 2 (plain + capture) | 2 concurrent (P2D_COLD_VERIFY=par) or 1 (struct) |

Item 1 gate per file (COLDGATE: structural check, expanded capture vs the concurrent plain run, what was printed; r1: printed output vs the round-1 plain run)

| file | cold gate | printed output vs round-1 plain |
|---|---|---|
| base_rate_cache | struct=OK plain=NA printed=capture | EQ |
| best_first_runtime | struct=OK plain=NA printed=capture | EQ |
| deductionrevision | struct=OK plain=NA printed=capture | EQ |
| direct | struct=OK plain=NA printed=capture | EQ |
| direct_compound_fact | struct=OK plain=NA printed=capture | EQ |
| evidence_semantics | struct=OK plain=NA printed=capture | EQ |
| existential_residual | struct=OK plain=NA printed=capture | EQ |
| experimental_toothbrush_member | struct=OK plain=NA printed=capture | EQ |
| explicit_exists | struct=OK plain=NA printed=capture | EQ |
| foldall_merged_outputs | struct=OK plain=NA printed=capture | EQ |
| forward_backward_compose | struct=OK plain=NA printed=capture | EQ |
| forward_incremental_base_rates | struct=FAIL:capture_rc=1;mk_replay_rc=1;no_expanded_capture plain=NA printed=plain second_run_ms=489 | EQ |
| frontier_pooling | struct=OK plain=NA printed=capture | EQ |
| idealized_confidence | struct=OK plain=NA printed=capture | EQ |
| implication_inversion | struct=OK plain=NA printed=capture | EQ |
| implication_premise | struct=OK plain=NA printed=capture | EQ |
| inheritance_aggregate_cycle | struct=OK plain=NA printed=capture | EQ |
| lifting_merge | struct=OK plain=NA printed=capture | EQ |
| logic_config | struct=OK plain=NA printed=capture | EQ |
| machine_failure_inversion | struct=OK plain=NA printed=capture | EQ |
| math | struct=OK plain=NA printed=capture | EQ |
| member_compat | struct=OK plain=NA printed=capture | EQ |
| merged_subgoal_rule_application | struct=OK plain=NA printed=capture | EQ |
| module_boundaries | struct=OK plain=NA printed=capture | EQ |
| nary_conjuction | struct=OK plain=NA printed=capture | EQ |
| negated_evidence_merge | struct=OK plain=NA printed=capture | EQ |
| negated_facts | struct=OK plain=NA printed=capture | EQ |
| numeric_pattern_dist | struct=OK plain=NA printed=capture | EQ |
| or_inversion_conditioned_merge | struct=OK plain=NA printed=capture | EQ |
| py_acceptance_s10_t2 | struct=OK plain=NA printed=capture | EQ |
| py_acceptance_s10_t3 | struct=OK plain=NA printed=capture | EQ |
| query_adds | struct=OK plain=NA printed=capture | EQ |
| query_compute_in_compound | struct=OK plain=NA printed=capture | EQ |
| query_materialize | struct=OK plain=NA printed=capture | EQ |
| raveninduction | struct=OK plain=NA printed=capture | EQ |
| raveninduction_implication_pettachainer | struct=OK plain=NA printed=capture | EQ |
| smokes | struct=OK plain=NA printed=capture | EQ |
| test | struct=OK plain=NA printed=capture | EQ |
| toothbrush | struct=OK plain=NA printed=capture | EQ |
| var_head | struct=OK plain=NA printed=capture | EQ |
