Cold path on 40 suite files (ms, summed over files)

| step | P2D (par) | P2E bg (repeat 1) |
|---|---|---|
| key + C export on the miss | 256 | 262 |
| proof_proto2 | 662 | 668 |
| gen_lazy | 1411 | 1427 |
| capture run | 66103 | 65557 |
| mk_replay | 825 | 815 |
| cold gate (structural, + plain compare in par) | 634 | 656 |
| wait for the plain run before answering | 100 | 0 |
| plain run (P2D (par): concurrent, normal priority; P2E bg (repeat 1): background, nice 19) | 64480 | 63722 |
| **cold wall time to the printed answer** | **71017** | **70370** |
| key miss to verification done | 71017 | 71280 |
| CPU of the steps before the answer (foreground) | 67973 | 67666 |
| CPU of the plain run | 64049 (on the answer path) | 63169 (background, after or beside the answer) |
| **CPU before the answer** | **132022** | **68106** |
| total CPU of the miss (answer + verification) | 132022 | 130835 |

Per file (P2E bg (repeat 1))

| file | cold wall ms | fg CPU ms | bg CPU ms | cold gate | background verification | printed vs round-1 plain |
|---|---|---|---|---|---|---|
| base_rate_cache | 1837 | 1740 | 1520 | struct=OK plain=NA printed=capture | result=EQ bytes=5409 rc=0 put=PUT | EQ |
| best_first_runtime | 1541 | 1470 | 1310 | struct=OK plain=NA printed=capture | result=EQ bytes=12719 rc=0 put=PUT | EQ |
| deductionrevision | 2462 | 2399 | 2320 | struct=OK plain=NA printed=capture | result=EQ bytes=14467 rc=0 put=PUT | EQ |
| direct | 755 | 680 | 610 | struct=OK plain=NA printed=capture | result=EQ bytes=3845 rc=0 put=PUT | EQ |
| direct_compound_fact | 214 | 150 | 90 | struct=OK plain=NA printed=capture | result=EQ bytes=166 rc=0 put=PUT | EQ |
| evidence_semantics | 1183 | 1110 | 1050 | struct=OK plain=NA printed=capture | result=EQ bytes=4655 rc=0 put=PUT | EQ |
| existential_residual | 1467 | 1400 | 1310 | struct=OK plain=NA printed=capture | result=EQ bytes=3690 rc=0 put=PUT | EQ |
| experimental_toothbrush_member | 860 | 790 | 680 | struct=OK plain=NA printed=capture | result=EQ bytes=7342 rc=0 put=PUT | EQ |
| explicit_exists | 2897 | 2829 | 2590 | struct=OK plain=NA printed=capture | result=EQ bytes=15039 rc=0 put=PUT | EQ |
| foldall_merged_outputs | 595 | 530 | 460 | struct=OK plain=NA printed=capture | result=EQ bytes=1344 rc=0 put=PUT | EQ |
| forward_backward_compose | 2208 | 2149 | 1860 | struct=OK plain=NA printed=capture | result=EQ bytes=16411 rc=0 put=PUT | EQ |
| forward_incremental_base_rates | 677 | 620 | 440 | struct=FAIL:capture_rc=1;mk_replay_rc=1;no_expanded_capture plain=NA printed=plain plain_from=background_run | result=NA (structural check failed; plain output printed) | EQ |
| frontier_pooling | 1429 | 1360 | 1230 | struct=OK plain=NA printed=capture | result=EQ bytes=9527 rc=0 put=PUT | EQ |
| idealized_confidence | 722 | 660 | 580 | struct=OK plain=NA printed=capture | result=EQ bytes=2526 rc=0 put=PUT | EQ |
| implication_inversion | 493 | 420 | 380 | struct=OK plain=NA printed=capture | result=EQ bytes=1054 rc=0 put=PUT | EQ |
| implication_premise | 1847 | 1770 | 1470 | struct=OK plain=NA printed=capture | result=EQ bytes=8758 rc=0 put=PUT | EQ |
| inheritance_aggregate_cycle | 1120 | 1060 | 990 | struct=OK plain=NA printed=capture | result=EQ bytes=6080 rc=0 put=PUT | EQ |
| lifting_merge | 1933 | 1870 | 1710 | struct=OK plain=NA printed=capture | result=EQ bytes=9507 rc=0 put=PUT | EQ |
| logic_config | 930 | 870 | 700 | struct=OK plain=NA printed=capture | result=EQ bytes=4696 rc=0 put=PUT | EQ |
| machine_failure_inversion | 1110 | 1050 | 960 | struct=OK plain=NA printed=capture | result=EQ bytes=7304 rc=0 put=PUT | EQ |
| math | 1026 | 970 | 880 | struct=OK plain=NA printed=capture | result=EQ bytes=1266 rc=0 put=PUT | EQ |
| member_compat | 807 | 740 | 660 | struct=OK plain=NA printed=capture | result=EQ bytes=6083 rc=0 put=PUT | EQ |
| merged_subgoal_rule_application | 776 | 700 | 640 | struct=OK plain=NA printed=capture | result=EQ bytes=2017 rc=0 put=PUT | EQ |
| module_boundaries | 259 | 190 | 140 | struct=OK plain=NA printed=capture | result=EQ bytes=317 rc=0 put=PUT | EQ |
| nary_conjuction | 294 | 230 | 170 | struct=OK plain=NA printed=capture | result=EQ bytes=263 rc=0 put=PUT | EQ |
| negated_evidence_merge | 614 | 550 | 490 | struct=OK plain=NA printed=capture | result=EQ bytes=2759 rc=0 put=PUT | EQ |
| negated_facts | 701 | 640 | 540 | struct=OK plain=NA printed=capture | result=EQ bytes=1477 rc=0 put=PUT | EQ |
| numeric_pattern_dist | 553 | 500 | 420 | struct=OK plain=NA printed=capture | result=EQ bytes=2891 rc=0 put=PUT | EQ |
| or_inversion_conditioned_merge | 1788 | 1720 | 1630 | struct=OK plain=NA printed=capture | result=EQ bytes=4794 rc=0 put=PUT | EQ |
| py_acceptance_s10_t2 | 6489 | 6380 | 6200 | struct=OK plain=NA printed=capture | result=EQ bytes=19906 rc=0 put=PUT | EQ |
| py_acceptance_s10_t3 | 6993 | 6930 | 6840 | struct=OK plain=NA printed=capture | result=EQ bytes=19906 rc=0 put=PUT | EQ |
| query_adds | 558 | 490 | 400 | struct=OK plain=NA printed=capture | result=EQ bytes=2539 rc=0 put=PUT | EQ |
| query_compute_in_compound | 1129 | 1060 | 1010 | struct=OK plain=NA printed=capture | result=EQ bytes=1158 rc=0 put=PUT | EQ |
| query_materialize | 497 | 440 | 430 | struct=OK plain=NA printed=capture | result=EQ bytes=2102 rc=0 put=PUT | EQ |
| raveninduction | 3048 | 2989 | 2900 | struct=OK plain=NA printed=capture | result=EQ bytes=11146 rc=0 put=PUT | EQ |
| raveninduction_implication_pettachainer | 945 | 890 | 810 | struct=OK plain=NA printed=capture | result=EQ bytes=5561 rc=0 put=PUT | EQ |
| smokes | 14188 | 14110 | 13909 | struct=OK plain=NA printed=capture | result=EQ bytes=22841 rc=0 put=PUT | EQ |
| test | 863 | 800 | 720 | struct=OK plain=NA printed=capture | result=EQ bytes=5742 rc=0 put=PUT | EQ |
| toothbrush | 1512 | 1440 | 1260 | struct=OK plain=NA printed=capture | result=EQ bytes=12619 rc=0 put=PUT | EQ |
| var_head | 1050 | 970 | 860 | struct=OK plain=NA printed=capture | result=EQ bytes=2500 rc=0 put=PUT | EQ |
