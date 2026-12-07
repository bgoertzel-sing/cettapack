Cold path on 40 suite files (ms, summed over files)

| step | P2D (par) | P2E bg (repeat 2) |
|---|---|---|
| key + C export on the miss | 256 | 264 |
| proof_proto2 | 662 | 646 |
| gen_lazy | 1411 | 1395 |
| capture run | 66103 | 65556 |
| mk_replay | 825 | 816 |
| cold gate (structural, + plain compare in par) | 634 | 646 |
| wait for the plain run before answering | 100 | 0 |
| plain run (P2D (par): concurrent, normal priority; P2E bg (repeat 2): background, nice 19) | 64480 | 63678 |
| **cold wall time to the printed answer** | **71017** | **70282** |
| key miss to verification done | 71017 | 71362 |
| CPU of the steps before the answer (foreground) | 67973 | 67594 |
| CPU of the plain run | 64049 (on the answer path) | 63189 (background, after or beside the answer) |
| **CPU before the answer** | **132022** | **68084** |
| total CPU of the miss (answer + verification) | 132022 | 130783 |

Per file (P2E bg (repeat 2))

| file | cold wall ms | fg CPU ms | bg CPU ms | cold gate | background verification | printed vs round-1 plain |
|---|---|---|---|---|---|---|
| base_rate_cache | 1992 | 1920 | 1700 | struct=OK plain=NA printed=capture | result=EQ bytes=5409 rc=0 put=PUT | EQ |
| best_first_runtime | 1574 | 1510 | 1330 | struct=OK plain=NA printed=capture | result=EQ bytes=12719 rc=0 put=PUT | EQ |
| deductionrevision | 2571 | 2509 | 2420 | struct=OK plain=NA printed=capture | result=EQ bytes=14467 rc=0 put=PUT | EQ |
| direct | 816 | 740 | 670 | struct=OK plain=NA printed=capture | result=EQ bytes=3845 rc=0 put=PUT | EQ |
| direct_compound_fact | 216 | 150 | 90 | struct=OK plain=NA printed=capture | result=EQ bytes=166 rc=0 put=PUT | EQ |
| evidence_semantics | 1307 | 1250 | 1050 | struct=OK plain=NA printed=capture | result=EQ bytes=4655 rc=0 put=PUT | EQ |
| existential_residual | 1497 | 1430 | 1340 | struct=OK plain=NA printed=capture | result=EQ bytes=3690 rc=0 put=PUT | EQ |
| experimental_toothbrush_member | 782 | 720 | 640 | struct=OK plain=NA printed=capture | result=EQ bytes=7342 rc=0 put=PUT | EQ |
| explicit_exists | 2837 | 2759 | 2570 | struct=OK plain=NA printed=capture | result=EQ bytes=15039 rc=0 put=PUT | EQ |
| foldall_merged_outputs | 601 | 540 | 470 | struct=OK plain=NA printed=capture | result=EQ bytes=1344 rc=0 put=PUT | EQ |
| forward_backward_compose | 2600 | 2539 | 1960 | struct=OK plain=NA printed=capture | result=EQ bytes=16411 rc=0 put=PUT | EQ |
| forward_incremental_base_rates | 711 | 640 | 490 | struct=FAIL:capture_rc=1;mk_replay_rc=1;no_expanded_capture plain=NA printed=plain plain_from=background_run | result=NA (structural check failed; plain output printed) | EQ |
| frontier_pooling | 1330 | 1270 | 1140 | struct=OK plain=NA printed=capture | result=EQ bytes=9527 rc=0 put=PUT | EQ |
| idealized_confidence | 739 | 670 | 600 | struct=OK plain=NA printed=capture | result=EQ bytes=2526 rc=0 put=PUT | EQ |
| implication_inversion | 535 | 470 | 500 | struct=OK plain=NA printed=capture | result=EQ bytes=1054 rc=0 put=PUT | EQ |
| implication_premise | 1650 | 1590 | 1380 | struct=OK plain=NA printed=capture | result=EQ bytes=8758 rc=0 put=PUT | EQ |
| inheritance_aggregate_cycle | 1107 | 1040 | 980 | struct=OK plain=NA printed=capture | result=EQ bytes=6080 rc=0 put=PUT | EQ |
| lifting_merge | 1940 | 1870 | 1750 | struct=OK plain=NA printed=capture | result=EQ bytes=9507 rc=0 put=PUT | EQ |
| logic_config | 935 | 870 | 720 | struct=OK plain=NA printed=capture | result=EQ bytes=4696 rc=0 put=PUT | EQ |
| machine_failure_inversion | 1148 | 1080 | 970 | struct=OK plain=NA printed=capture | result=EQ bytes=7304 rc=0 put=PUT | EQ |
| math | 1010 | 950 | 880 | struct=OK plain=NA printed=capture | result=EQ bytes=1266 rc=0 put=PUT | EQ |
| member_compat | 806 | 730 | 650 | struct=OK plain=NA printed=capture | result=EQ bytes=6083 rc=0 put=PUT | EQ |
| merged_subgoal_rule_application | 735 | 670 | 620 | struct=OK plain=NA printed=capture | result=EQ bytes=2017 rc=0 put=PUT | EQ |
| module_boundaries | 215 | 150 | 80 | struct=OK plain=NA printed=capture | result=EQ bytes=317 rc=0 put=PUT | EQ |
| nary_conjuction | 280 | 220 | 160 | struct=OK plain=NA printed=capture | result=EQ bytes=263 rc=0 put=PUT | EQ |
| negated_evidence_merge | 571 | 500 | 430 | struct=OK plain=NA printed=capture | result=EQ bytes=2759 rc=0 put=PUT | EQ |
| negated_facts | 698 | 620 | 550 | struct=OK plain=NA printed=capture | result=EQ bytes=1477 rc=0 put=PUT | EQ |
| numeric_pattern_dist | 546 | 470 | 449 | struct=OK plain=NA printed=capture | result=EQ bytes=2891 rc=0 put=PUT | EQ |
| or_inversion_conditioned_merge | 1805 | 1740 | 1660 | struct=OK plain=NA printed=capture | result=EQ bytes=4794 rc=0 put=PUT | EQ |
| py_acceptance_s10_t2 | 6461 | 6390 | 6170 | struct=OK plain=NA printed=capture | result=EQ bytes=19906 rc=0 put=PUT | EQ |
| py_acceptance_s10_t3 | 6518 | 6449 | 6200 | struct=OK plain=NA printed=capture | result=EQ bytes=19906 rc=0 put=PUT | EQ |
| query_adds | 591 | 520 | 450 | struct=OK plain=NA printed=capture | result=EQ bytes=2539 rc=0 put=PUT | EQ |
| query_compute_in_compound | 1164 | 1100 | 1110 | struct=OK plain=NA printed=capture | result=EQ bytes=1158 rc=0 put=PUT | EQ |
| query_materialize | 491 | 420 | 340 | struct=OK plain=NA printed=capture | result=EQ bytes=2102 rc=0 put=PUT | EQ |
| raveninduction | 3092 | 3029 | 2940 | struct=OK plain=NA printed=capture | result=EQ bytes=11146 rc=0 put=PUT | EQ |
| raveninduction_implication_pettachainer | 946 | 880 | 800 | struct=OK plain=NA printed=capture | result=EQ bytes=5561 rc=0 put=PUT | EQ |
| smokes | 14287 | 14209 | 14010 | struct=OK plain=NA printed=capture | result=EQ bytes=22841 rc=0 put=PUT | EQ |
| test | 968 | 900 | 790 | struct=OK plain=NA printed=capture | result=EQ bytes=5742 rc=0 put=PUT | EQ |
| toothbrush | 1261 | 1200 | 1110 | struct=OK plain=NA printed=capture | result=EQ bytes=12619 rc=0 put=PUT | EQ |
| var_head | 949 | 880 | 1020 | struct=OK plain=NA printed=capture | result=EQ bytes=2500 rc=0 put=PUT | EQ |
