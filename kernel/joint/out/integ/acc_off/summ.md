| workload | B chainer ms | E replay+sig ms | kernel x | gate (rounds) | routed-exact | router ms | router x | rcs plain/replay |
|---|---|---|---|---|---|---|---|---|
| base_rate_acceptance_game_pettachainer | 6392 | 7136 | 0.90 | PASS PASS PASS | no (no native answer) | 6392 | 1.00 | 0,0,0/0,0,0 |
| deductionrevision | 2262 | 2720 | 0.83 | PASS PASS PASS | no (cost) | 2262 | 1.00 | 0,0,0/0,0,0 |
| direct | 623 | 105 | 5.93 | PASS PASS PASS | yes | 105 | 5.93 | 0,0,0/0,0,0 |
| existential_residual | 1386 | 113 | 12.27 | PASS PASS PASS | yes | 113 | 12.27 | 0,0,0/0,0,0 |
| flyingraven | 8626 | 8243 | 1.05 | PASS PASS PASS | no (no native answer) | 8626 | 1.00 | 0,0,0/0,0,0 |
| machine_failure_inversion | 823 | 84 | 9.80 | PASS PASS PASS | yes | 84 | 9.80 | 0,0,0/0,0,0 |
| raveninduction | 3216 | 162 | 19.85 | PASS PASS PASS | yes | 162 | 19.85 | 0,0,0/0,0,0 |
| raveninduction_implication_pettachainer | 976 | 192 | 5.08 | PASS PASS PASS | yes | 192 | 5.08 | 0,0,0/0,0,0 |
| s0_w2_wmtm | 24417 | 23236 | 1.05 | PASS PASS PASS | no (cost) | 24417 | 1.00 | 0,0,0/0,0,0 |
| s0_w3_benchgen | 76393 | 910 | 83.95 | PASS PASS PASS | yes | 910 | 83.95 | 0,0,0/0,0,0 |
| smokes | 14094 | 85 | 165.81 | PASS PASS PASS | yes | 85 | 165.81 | 0,0,0/0,0,0 |
| stationops_fold_inverse | 738 | 764 | 0.97 | PASS PASS PASS | no (cost) | 738 | 1.00 | 0,0,0/0,0,0 |
| toothbrush | 1249 | 94 | 13.29 | PASS PASS PASS | yes | 94 | 13.29 | 0,0,0/0,0,0 |

Signature check in the router column: per-round sig_ms from accept.sh (C t_cc full key + replay sha since review 1)
Sum of medians: chainer 141195 ms, router 44180 ms -> 3.20x

| workload | Cs ms | Vs ms | Di ms | Tij ms/query | queries | B ms | E ms | K runs |
|---|---|---|---|---|---|---|---|---|
| base_rate_acceptance_game_pettachainer | 336 | 8085 | -953 | nan | 0 | 6392 | 7136 | n/a (not routed) |
| deductionrevision | 73 | 2111 | 6 | 1314.5 | 2 | 2262 | 2720 | n/a (not routed) |
| direct | 109 | 629 | 78 | -48.7 | 3 | 623 | 105 | 1.42 |
| existential_residual | 253 | 1325 | -8 | 3.6 | 5 | 1386 | 113 | 1.24 |
| flyingraven | 87 | 9015 | 11 | 2716.0 | 3 | 8626 | 8243 | n/a (not routed) |
| machine_failure_inversion | 167 | 868 | -4 | -3.2 | 4 | 823 | 84 | 1.40 |
| raveninduction | 187 | 2594 | -15 | -16.0 | 1 | 3216 | 162 | 0.91 |
| raveninduction_implication_pettachainer | 157 | 702 | -47 | 43.0 | 1 | 976 | 192 | 1.10 |
| s0_w2_wmtm | 173 | 0 | nan | nan | 14 | 24417 | 23236 | n/a (not routed) |
| s0_w3_benchgen | 829 | 72245 | 126 | 120.3 | 3 | 76393 | 910 | 0.97 |
| smokes | 112 | 14659 | 21 | -18.0 | 1 | 14094 | 85 | 1.05 |
| stationops_fold_inverse | 75 | 826 | 7 | 190.7 | 3 | 738 | 764 | n/a (not routed) |
| toothbrush | 211 | 1157 | -5 | -9.0 | 1 | 1249 | 94 | 1.18 |

Cold detail: export_py_ms (python export_kb3 inside sigcache MISS), cexport = in-process C export (0014) run minus empty run:
  base_rate_acceptance_game_pettachainer export_py=128.6 cexport_run=176 empty=6 sig_hit=77 (inner 45.2)
  deductionrevision export_py=85.9 cexport_run=27 empty=6 sig_hit=77 (inner 45.3)
  direct export_py=291.9 cexport_run=28 empty=6 sig_hit=75 (inner 41.2)
  existential_residual export_py=81.3 cexport_run=31 empty=109 sig_hit=74 (inner 42.2)
  flyingraven export_py=170.6 cexport_run=30 empty=7 sig_hit=75 (inner 42.4)
  machine_failure_inversion export_py=279.8 cexport_run=128 empty=53 sig_hit=191 (inner 98.2)
  raveninduction export_py=145.7 cexport_run=44 empty=5 sig_hit=85 (inner 54.8)
  raveninduction_implication_pettachainer export_py=93.2 cexport_run=27 empty=7 sig_hit=72 (inner 41.4)
  s0_w2_wmtm export_py=1175.2 cexport_run=111 empty=7 sig_hit=74 (inner 42.7)
  s0_w3_benchgen export_py=496.3 cexport_run=44 empty=5 sig_hit=131 (inner 99.8)
  smokes export_py=293.5 cexport_run=65 empty=7 sig_hit=77 (inner 43.4)
  stationops_fold_inverse export_py=70.5 cexport_run=27 empty=49 sig_hit=189 (inner 72.0)
  toothbrush export_py=157.6 cexport_run=46 empty=19 sig_hit=134 (inner 65.9)
