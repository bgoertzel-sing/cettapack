Cold path on 40 suite files (ms, summed over files)

| step | P2D (par) | P2E bg (repeat 3) |
|---|---|---|
| key + C export on the miss | 256 | 270 |
| proof_proto2 | 662 | 662 |
| gen_lazy | 1411 | 1414 |
| capture run | 66103 | 67775 |
| mk_replay | 825 | 845 |
| cold gate (structural, + plain compare in par) | 634 | 684 |
| wait for the plain run before answering | 100 | 1 |
| plain run (P2D (par): concurrent, normal priority; P2E bg (repeat 3): background, nice 19) | 64480 | 66331 |
| **cold wall time to the printed answer** | **71017** | **72632** |
| key miss to verification done | 71017 | 73693 |
| CPU of the steps before the answer (foreground) | 67973 | 69794 |
| CPU of the plain run | 64049 (on the answer path) | 65826 (background, after or beside the answer) |
| **CPU before the answer** | **132022** | **70244** |
| total CPU of the miss (answer + verification) | 132022 | 135620 |

Per file (P2E bg (repeat 3))

| file | cold wall ms | fg CPU ms | bg CPU ms | cold gate | background verification | printed vs round-1 plain |
|---|---|---|---|---|---|---|
| base_rate_cache | 1869 | 1800 | 1540 | struct=OK plain=NA printed=capture | result=EQ bytes=5409 rc=0 put=PUT | EQ |
| best_first_runtime | 1579 | 1510 | 1320 | struct=OK plain=NA printed=capture | result=EQ bytes=12719 rc=0 put=PUT | EQ |
| deductionrevision | 2466 | 2379 | 2329 | struct=OK plain=NA printed=capture | result=EQ bytes=14467 rc=0 put=PUT | EQ |
| direct | 807 | 740 | 650 | struct=OK plain=NA printed=capture | result=EQ bytes=3845 rc=0 put=PUT | EQ |
| direct_compound_fact | 210 | 150 | 90 | struct=OK plain=NA printed=capture | result=EQ bytes=166 rc=0 put=PUT | EQ |
| evidence_semantics | 1211 | 1150 | 1080 | struct=OK plain=NA printed=capture | result=EQ bytes=4655 rc=0 put=PUT | EQ |
| existential_residual | 1400 | 1330 | 1240 | struct=OK plain=NA printed=capture | result=EQ bytes=3690 rc=0 put=PUT | EQ |
| experimental_toothbrush_member | 786 | 720 | 650 | struct=OK plain=NA printed=capture | result=EQ bytes=7342 rc=0 put=PUT | EQ |
| explicit_exists | 2995 | 2929 | 2679 | struct=OK plain=NA printed=capture | result=EQ bytes=15039 rc=0 put=PUT | EQ |
| foldall_merged_outputs | 590 | 520 | 450 | struct=OK plain=NA printed=capture | result=EQ bytes=1344 rc=0 put=PUT | EQ |
| forward_backward_compose | 2217 | 2139 | 1890 | struct=OK plain=NA printed=capture | result=EQ bytes=16411 rc=0 put=PUT | EQ |
| forward_incremental_base_rates | 655 | 560 | 450 | struct=FAIL:capture_rc=1;mk_replay_rc=1;no_expanded_capture plain=NA printed=plain plain_from=background_run | result=NA (structural check failed; plain output printed) | EQ |
| frontier_pooling | 1431 | 1360 | 1330 | struct=OK plain=NA printed=capture | result=EQ bytes=9527 rc=0 put=PUT | EQ |
| idealized_confidence | 740 | 680 | 610 | struct=OK plain=NA printed=capture | result=EQ bytes=2526 rc=0 put=PUT | EQ |
| implication_inversion | 755 | 680 | 460 | struct=OK plain=NA printed=capture | result=EQ bytes=1054 rc=0 put=PUT | EQ |
| implication_premise | 1636 | 1550 | 1380 | struct=OK plain=NA printed=capture | result=EQ bytes=8758 rc=0 put=PUT | EQ |
| inheritance_aggregate_cycle | 1062 | 1000 | 920 | struct=OK plain=NA printed=capture | result=EQ bytes=6080 rc=0 put=PUT | EQ |
| lifting_merge | 1870 | 1790 | 1680 | struct=OK plain=NA printed=capture | result=EQ bytes=9507 rc=0 put=PUT | EQ |
| logic_config | 936 | 870 | 710 | struct=OK plain=NA printed=capture | result=EQ bytes=4696 rc=0 put=PUT | EQ |
| machine_failure_inversion | 1251 | 1190 | 1000 | struct=OK plain=NA printed=capture | result=EQ bytes=7304 rc=0 put=PUT | EQ |
| math | 1126 | 1060 | 910 | struct=OK plain=NA printed=capture | result=EQ bytes=1266 rc=0 put=PUT | EQ |
| member_compat | 854 | 780 | 690 | struct=OK plain=NA printed=capture | result=EQ bytes=6083 rc=0 put=PUT | EQ |
| merged_subgoal_rule_application | 768 | 700 | 630 | struct=OK plain=NA printed=capture | result=EQ bytes=2017 rc=0 put=PUT | EQ |
| module_boundaries | 219 | 160 | 99 | struct=OK plain=NA printed=capture | result=EQ bytes=317 rc=0 put=PUT | EQ |
| nary_conjuction | 386 | 300 | 280 | struct=OK plain=NA printed=capture | result=EQ bytes=263 rc=0 put=PUT | EQ |
| negated_evidence_merge | 589 | 530 | 450 | struct=OK plain=NA printed=capture | result=EQ bytes=2759 rc=0 put=PUT | EQ |
| negated_facts | 728 | 660 | 570 | struct=OK plain=NA printed=capture | result=EQ bytes=1477 rc=0 put=PUT | EQ |
| numeric_pattern_dist | 540 | 460 | 420 | struct=OK plain=NA printed=capture | result=EQ bytes=2891 rc=0 put=PUT | EQ |
| or_inversion_conditioned_merge | 1813 | 1750 | 1670 | struct=OK plain=NA printed=capture | result=EQ bytes=4794 rc=0 put=PUT | EQ |
| py_acceptance_s10_t2 | 6899 | 6839 | 6580 | struct=OK plain=NA printed=capture | result=EQ bytes=19906 rc=0 put=PUT | EQ |
| py_acceptance_s10_t3 | 7136 | 7030 | 7180 | struct=OK plain=NA printed=capture | result=EQ bytes=19906 rc=0 put=PUT | EQ |
| query_adds | 559 | 500 | 410 | struct=OK plain=NA printed=capture | result=EQ bytes=2539 rc=0 put=PUT | EQ |
| query_compute_in_compound | 1220 | 1140 | 1240 | struct=OK plain=NA printed=capture | result=EQ bytes=1158 rc=0 put=PUT | EQ |
| query_materialize | 495 | 420 | 350 | struct=OK plain=NA printed=capture | result=EQ bytes=2102 rc=0 put=PUT | EQ |
| raveninduction | 3006 | 2939 | 2869 | struct=OK plain=NA printed=capture | result=EQ bytes=11146 rc=0 put=PUT | EQ |
| raveninduction_implication_pettachainer | 1049 | 980 | 880 | struct=OK plain=NA printed=capture | result=EQ bytes=5561 rc=0 put=PUT | EQ |
| smokes | 15546 | 15479 | 15370 | struct=OK plain=NA printed=capture | result=EQ bytes=22841 rc=0 put=PUT | EQ |
| test | 947 | 880 | 770 | struct=OK plain=NA printed=capture | result=EQ bytes=5742 rc=0 put=PUT | EQ |
| toothbrush | 1346 | 1270 | 1200 | struct=OK plain=NA printed=capture | result=EQ bytes=12619 rc=0 put=PUT | EQ |
| var_head | 940 | 870 | 800 | struct=OK plain=NA printed=capture | result=EQ bytes=2500 rc=0 put=PUT | EQ |
