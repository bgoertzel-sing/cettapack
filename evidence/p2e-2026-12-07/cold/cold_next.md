Cold path on 40 suite files (ms, summed over files)

| step | P2D (par) | P2E next |
|---|---|---|
| key + C export on the miss | 256 | 276 |
| proof_proto2 | 662 | 656 |
| gen_lazy | 1411 | 1393 |
| capture run | 66103 | 64313 |
| mk_replay | 825 | 854 |
| cold gate (structural, + plain compare in par) | 634 | 670 |
| wait for the plain run before answering | 100 | 587 |
| plain run (P2D (par): concurrent, normal priority; P2E next: none on the miss; shown: the next request, served by the chainer, whose run is the verification) | 64480 | (61192) |
| **cold wall time to the printed answer** | **71017** | **69744** |
| verification | at the miss | at the next request (its chainer run) |
| CPU of the steps before the answer (foreground) | 67973 | 66815 |
| CPU of the plain run | 64049 (on the answer path) | 0 (none on the miss) |
| **CPU before the answer** | **132022** | **66815** |
| total CPU of the miss (answer + verification) | 132022 | 66815 |

Per file (P2E next)

| file | cold wall ms | fg CPU ms | bg CPU ms | cold gate | background verification | printed vs round-1 plain |
|---|---|---|---|---|---|---|
| base_rate_cache | 1893 | 1800 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=5409 rc=0 put=PUT | ? |
| best_first_runtime | 1505 | 1440 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=12719 rc=0 put=PUT | ? |
| deductionrevision | 2657 | 2579 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=14467 rc=0 put=PUT | ? |
| direct | 827 | 750 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=3845 rc=0 put=PUT | ? |
| direct_compound_fact | 264 | 190 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=166 rc=0 put=PUT | ? |
| evidence_semantics | 1162 | 1090 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=4655 rc=0 put=PUT | ? |
| existential_residual | 1487 | 1420 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=3690 rc=0 put=PUT | ? |
| experimental_toothbrush_member | 803 | 730 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=7342 rc=0 put=PUT | ? |
| explicit_exists | 3586 | 3519 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=15039 rc=0 put=PUT | ? |
| foldall_merged_outputs | 563 | 490 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=1344 rc=0 put=PUT | ? |
| forward_backward_compose | 2241 | 2169 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=16411 rc=0 put=PUT | ? |
| forward_incremental_base_rates | 1350 | 1270 | 0 | struct=FAIL:capture_rc=1;mk_replay_rc=1;no_expanded_capture plain=NA printed=plain plain_from=second_run | result=NA (structural check failed; plain output printed) | ? |
| frontier_pooling | 1413 | 1350 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=9527 rc=0 put=PUT | ? |
| idealized_confidence | 830 | 740 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=2526 rc=0 put=PUT | ? |
| implication_inversion | 588 | 520 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=1054 rc=0 put=PUT | ? |
| implication_premise | 1714 | 1630 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=8758 rc=0 put=PUT | ? |
| inheritance_aggregate_cycle | 1324 | 1240 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=6080 rc=0 put=PUT | ? |
| lifting_merge | 1903 | 1840 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=9507 rc=0 put=PUT | ? |
| logic_config | 888 | 820 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=4696 rc=0 put=PUT | ? |
| machine_failure_inversion | 1003 | 940 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=7304 rc=0 put=PUT | ? |
| math | 935 | 860 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=1266 rc=0 put=PUT | ? |
| member_compat | 831 | 760 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=6083 rc=0 put=PUT | ? |
| merged_subgoal_rule_application | 809 | 740 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=2017 rc=0 put=PUT | ? |
| module_boundaries | 203 | 140 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=317 rc=0 put=PUT | ? |
| nary_conjuction | 279 | 190 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=263 rc=0 put=PUT | ? |
| negated_evidence_merge | 551 | 470 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=2759 rc=0 put=PUT | ? |
| negated_facts | 695 | 620 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=1477 rc=0 put=PUT | ? |
| numeric_pattern_dist | 540 | 470 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=2891 rc=0 put=PUT | ? |
| or_inversion_conditioned_merge | 1715 | 1630 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=4794 rc=0 put=PUT | ? |
| py_acceptance_s10_t2 | 6787 | 6700 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=19906 rc=0 put=PUT | ? |
| py_acceptance_s10_t3 | 6155 | 6080 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=19906 rc=0 put=PUT | ? |
| query_adds | 547 | 480 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=2539 rc=0 put=PUT | ? |
| query_compute_in_compound | 1064 | 990 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=1158 rc=0 put=PUT | ? |
| query_materialize | 496 | 430 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=2102 rc=0 put=PUT | ? |
| raveninduction | 3268 | 3209 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=11146 rc=0 put=PUT | ? |
| raveninduction_implication_pettachainer | 970 | 900 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=5561 rc=0 put=PUT | ? |
| smokes | 12854 | 12779 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=22841 rc=0 put=PUT | ? |
| test | 853 | 790 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=5742 rc=0 put=PUT | ? |
| toothbrush | 1289 | 1220 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=12619 rc=0 put=PUT | ? |
| var_head | 902 | 830 | 0 | struct=OK plain=NA printed=capture | result=EQ bytes=2500 rc=0 put=PUT | ? |
