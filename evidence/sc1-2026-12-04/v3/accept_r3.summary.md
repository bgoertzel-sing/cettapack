| workload | B chainer ms | E replay+sig ms | kernel x | gate (rounds) | routed-exact | router ms | router x | rcs plain/replay |
|---|---|---|---|---|---|---|---|---|
| base_rate_acceptance_game_pettachainer | 7170 | 243 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 7268 | 0.99 | 0,0,0/1,1,1 |
| deductionrevision | 3133 | 635 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 3439 | 0.91 | 0,0,0/1,1,1 |
| direct | 762 | 180 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 855 | 0.89 | 0,0,0/1,1,1 |
| existential_residual | 1252 | 187 | 6.70 | PASS PASS PASS | yes | 187 | 6.70 | 0,0,0/0,0,0 |
| flyingraven | 9213 | 9601 | 0.96 | PASS PASS PASS | no (cost) | 9346 | 0.99 | 0,0,0/0,0,0 |
| machine_failure_inversion | 1511 | 195 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 1594 | 0.95 | 0,0,0/1,1,1 |
| raveninduction | 4133 | 177 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 4213 | 0.98 | 0,0,0/1,1,1 |
| raveninduction_implication_pettachainer | 1171 | 267 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 1320 | 0.89 | 0,0,0/1,1,1 |
| s0_w2_wmtm | 22574 | 23415 | 0.96 | PASS PASS PASS | no (cost) | 22680 | 1.00 | 0,0,0/0,0,0 |
| s0_w3_benchgen | 69910 | 1063 | 65.77 | PASS PASS PASS | yes | 1063 | 65.77 | 0,0,0/0,0,0 |
| smokes | 16619 | 485 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 16827 | 0.99 | 0,0,0/1,1,1 |
| stationops_fold_inverse | 516 | 667 | 0.77 | PASS PASS PASS | no (cost) | 594 | 0.87 | 0,0,0/0,0,0 |
| toothbrush | 1089 | 175 | 6.22 | PASS PASS PASS | yes | 175 | 6.22 | 0,0,0/0,0,0 |

Signature check in the router column: python sigcache.py HIT wall
Sum of medians: chainer 139053 ms, router 69561 ms -> 2.00x

| workload | Cs ms | Vs ms | Di ms | Tij ms/query | queries | B ms | E ms | K runs |
|---|---|---|---|---|---|---|---|---|
| base_rate_acceptance_game_pettachainer | 147 | 8081 | 94 | nan | 0 | 7170 | 243 | n/a (not routed) |
| deductionrevision | 192 | 4203 | 89 | -13.0 | 2 | 3133 | 635 | n/a (not routed) |
| direct | 330 | 1200 | 62 | -25.0 | 3 | 762 | 180 | n/a (not routed) |
| existential_residual | 277 | 1378 | 42 | -5.0 | 5 | 1252 | 187 | 1.55 |
| flyingraven | 175 | 9382 | 1 | 3121.3 | 3 | 9213 | 9601 | n/a (not routed) |
| machine_failure_inversion | 180 | 1346 | 12 | 5.5 | 4 | 1511 | 195 | n/a (not routed) |
| raveninduction | 154 | 5212 | -2 | 12.0 | 1 | 4133 | 177 | n/a (not routed) |
| raveninduction_implication_pettachainer | 214 | 1130 | -34 | 6.0 | 1 | 1171 | 267 | n/a (not routed) |
| s0_w2_wmtm | 166 | 0 | nan | nan | 14 | 22574 | 23415 | n/a (not routed) |
| s0_w3_benchgen | 783 | 72460 | 43 | 7.0 | 3 | 69910 | 1063 | 1.06 |
| smokes | 112 | 14641 | -79 | 171.0 | 1 | 16619 | 485 | n/a (not routed) |
| stationops_fold_inverse | 153 | 638 | -43 | 168.3 | 3 | 516 | 667 | n/a (not routed) |
| toothbrush | 140 | 1134 | 23 | -22.0 | 1 | 1089 | 175 | 1.39 |

Cold detail: export_py_ms (python export_kb3 inside sigcache MISS), cexport = in-process C export (0014) run minus empty run:
  base_rate_acceptance_game_pettachainer export_py=150.5 cexport_run=49 empty=92 sig_hit=202 (inner 65.0)
  deductionrevision export_py=122.7 cexport_run=102 empty=80 sig_hit=216 (inner 99.1)
  direct export_py=71.8 cexport_run=197 empty=94 sig_hit=187 (inner 93.9)
  existential_residual export_py=214.4 cexport_run=125 empty=60 sig_hit=293 (inner 140.1)
  flyingraven export_py=68.7 cexport_run=38 empty=82 sig_hit=77 (inner 40.5)
  machine_failure_inversion export_py=99.1 cexport_run=29 empty=15 sig_hit=90 (inner 54.9)
  raveninduction export_py=219.2 cexport_run=30 empty=5 sig_hit=231 (inner 110.9)
  raveninduction_implication_pettachainer export_py=208.0 cexport_run=29 empty=19 sig_hit=147 (inner 99.5)
  s0_w2_wmtm export_py=1504.7 cexport_run=131 empty=7 sig_hit=77 (inner 43.0)
  s0_w3_benchgen export_py=251.7 cexport_run=50 empty=6 sig_hit=140 (inner 95.5)
  smokes export_py=71.5 cexport_run=41 empty=8 sig_hit=86 (inner 42.7)
  stationops_fold_inverse export_py=62.4 cexport_run=45 empty=6 sig_hit=76 (inner 42.7)
  toothbrush export_py=175.5 cexport_run=29 empty=6 sig_hit=76 (inner 41.1)
