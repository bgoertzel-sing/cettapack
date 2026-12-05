| workload | B chainer ms | E replay+sig ms | kernel x | gate (rounds) | routed-exact | router ms | router x | rcs plain/replay |
|---|---|---|---|---|---|---|---|---|
| base_rate_acceptance_game_pettachainer | 5896 | 5689 | 1.04 | PASS PASS PASS | no (no native answer) | 5896 | 1.00 | 0,0,0/0,0,0 |
| deductionrevision | 2482 | 2622 | 0.95 | PASS PASS PASS | no (cost) | 2482 | 1.00 | 0,0,0/0,0,0 |
| direct | 634 | 95 | 6.67 | PASS PASS PASS | yes | 95 | 6.67 | 0,0,0/0,0,0 |
| existential_residual | 1200 | 99 | 12.12 | PASS PASS PASS | yes | 99 | 12.12 | 0,0,0/0,0,0 |
| flyingraven | 7144 | 6964 | 1.03 | PASS PASS PASS | no (cost) | 7144 | 1.00 | 0,0,0/0,0,0 |
| machine_failure_inversion | 854 | 88 | 9.70 | PASS PASS PASS | yes | 88 | 9.70 | 0,0,0/0,0,0 |
| raveninduction | 2483 | 139 | 17.86 | PASS PASS PASS | yes | 139 | 17.86 | 0,0,0/0,0,0 |
| raveninduction_implication_pettachainer | 708 | 85 | 8.33 | PASS PASS PASS | yes | 85 | 8.33 | 0,0,0/0,0,0 |
| s0_w2_wmtm | 17367 | 17804 | 0.98 | PASS PASS PASS | no (cost) | 17367 | 1.00 | 0,0,0/0,0,0 |
| s0_w3_benchgen | 51149 | 472 | 108.37 | PASS PASS PASS | yes | 472 | 108.37 | 0,0,0/0,0,0 |
| smokes | 11725 | 106 | 110.61 | PASS PASS PASS | yes | 106 | 110.61 | 0,0,0/0,0,0 |
| stationops_fold_inverse | 475 | 469 | 1.01 | PASS PASS PASS | no (cost) | 475 | 1.00 | 0,0,0/0,0,0 |
| toothbrush | 1077 | 86 | 12.52 | PASS PASS PASS | yes | 86 | 12.52 | 0,0,0/0,0,0 |

Signature check in the router column: per-round sig_ms from accept.sh (C t_cc full key + replay sha since review 1)
Sum of medians: chainer 103194 ms, router 34534 ms -> 2.99x

| workload | Cs ms | Vs ms | Di ms | Tij ms/query | queries | B ms | E ms | K runs |
|---|---|---|---|---|---|---|---|---|
| base_rate_acceptance_game_pettachainer | 76 | 5743 | -200 | nan | 0 | 5896 | 5689 | n/a (not routed) |
| deductionrevision | 85 | 2187 | 11 | 1268.0 | 2 | 2482 | 2622 | n/a (not routed) |
| direct | 103 | 609 | -14 | 1.7 | 3 | 634 | 95 | 1.32 |
| existential_residual | 95 | 1180 | 7 | 2.2 | 5 | 1200 | 99 | 1.16 |
| flyingraven | 101 | 6877 | 1 | 2293.0 | 3 | 7144 | 6964 | n/a (not routed) |
| machine_failure_inversion | 111 | 855 | 1 | 0.0 | 4 | 854 | 88 | 1.26 |
| raveninduction | 73 | 2484 | 5 | 23.0 | 1 | 2483 | 139 | 1.09 |
| raveninduction_implication_pettachainer | 437 | 778 | 4 | 1.0 | 1 | 708 | 85 | 1.95 |
| s0_w2_wmtm | 142 | 0 | nan | nan | 14 | 17367 | 17804 | n/a (not routed) |
| s0_w3_benchgen | 587 | 54972 | 12 | 47.0 | 3 | 51149 | 472 | 1.10 |
| smokes | 165 | 12223 | 19 | 3.0 | 1 | 11725 | 106 | 1.07 |
| stationops_fold_inverse | 138 | 450 | 10 | 126.0 | 3 | 475 | 469 | n/a (not routed) |
| toothbrush | 76 | 1122 | 3 | -10.0 | 1 | 1077 | 86 | 1.21 |

Cold detail: export_py_ms (python export_kb3 inside sigcache MISS), cexport = in-process C export (0014) run minus empty run:
  base_rate_acceptance_game_pettachainer export_py=65.1 cexport_run=27 empty=6 sig_hit=124 (inner 80.5)
  deductionrevision export_py=91.4 cexport_run=28 empty=6 sig_hit=71 (inner 40.7)
  direct export_py=61.4 cexport_run=35 empty=6 sig_hit=73 (inner 41.0)
  existential_residual export_py=79.5 cexport_run=29 empty=7 sig_hit=73 (inner 41.5)
  flyingraven export_py=65.1 cexport_run=29 empty=6 sig_hit=73 (inner 41.6)
  machine_failure_inversion export_py=80.2 cexport_run=63 empty=27 sig_hit=78 (inner 44.2)
  raveninduction export_py=73.4 cexport_run=27 empty=6 sig_hit=77 (inner 41.5)
  raveninduction_implication_pettachainer export_py=786.9 cexport_run=310 empty=7 sig_hit=95 (inner 63.7)
  s0_w2_wmtm export_py=915.9 cexport_run=107 empty=5 sig_hit=73 (inner 42.2)
  s0_w3_benchgen export_py=316.9 cexport_run=43 empty=6 sig_hit=128 (inner 91.5)
  smokes export_py=694.4 cexport_run=48 empty=5 sig_hit=71 (inner 41.5)
  stationops_fold_inverse export_py=419.6 cexport_run=26 empty=5 sig_hit=72 (inner 41.5)
  toothbrush export_py=77.4 cexport_run=27 empty=6 sig_hit=71 (inner 41.1)
