| workload | B chainer ms | E replay+sig ms | kernel x | gate (rounds) | routed-exact | router ms | router x | rcs plain/replay |
|---|---|---|---|---|---|---|---|---|
| deductionrevision | 3133 | 272 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 3135 | 1.00 | 0,0,0/1,1,1 |
| direct | 762 | 88 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 763 | 1.00 | 0,0,0/1,1,1 |
| existential_residual | 1252 | 116 | 10.79 | PASS PASS PASS | yes | 116 | 10.79 | 0,0,0/0,0,0 |
| flyingraven | 9213 | 9456 | 0.97 | PASS PASS PASS | no (cost) | 9215 | 1.00 | 0,0,0/0,0,0 |
| machine_failure_inversion | 1511 | 125 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 1513 | 1.00 | 0,0,0/1,1,1 |
| raveninduction | 4133 | 99 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 4135 | 1.00 | 0,0,0/1,1,1 |
| raveninduction_implication_pettachainer | 1171 | 120 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 1173 | 1.00 | 0,0,0/1,1,1 |
| s0_w2_wmtm | 22574 | 23296 | 0.97 | PASS PASS PASS | no (cost) | 22576 | 1.00 | 0,0,0/0,0,0 |
| s0_w3_benchgen | 69910 | 355 | 196.93 | PASS PASS PASS | yes | 355 | 196.93 | 0,0,0/0,0,0 |
| smokes | 16619 | 279 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 16621 | 1.00 | 0,0,0/1,1,1 |
| stationops_fold_inverse | 516 | 591 | 0.87 | PASS PASS PASS | no (cost) | 518 | 1.00 | 0,0,0/0,0,0 |
| toothbrush | 1089 | 104 | 10.47 | PASS PASS PASS | yes | 104 | 10.47 | 0,0,0/0,0,0 |
| base_rate_acceptance_game_pettachainer | 6850 | 6593 | 1.04 | PASS PASS PASS | yes | 6593 | 1.04 | 0,0,0/0,0,0 |

Signature check in the router column: C t_cc HIT wall median (csig.sh)
Sum of medians: chainer 138733 ms, router 66817 ms -> 2.08x

| workload | Cs ms | Vs ms | Di ms | Tij ms/query | queries | B ms | E ms | K runs |
|---|---|---|---|---|---|---|---|---|
| deductionrevision | 192 | 4203 | 89 | -13.0 | 2 | 3133 | 272 | n/a (not routed) |
| direct | 330 | 1200 | 62 | -25.0 | 3 | 762 | 88 | n/a (not routed) |
| existential_residual | 277 | 1378 | 42 | -5.0 | 5 | 1252 | 116 | 1.46 |
| flyingraven | 175 | 9382 | 1 | 3121.3 | 3 | 9213 | 9456 | n/a (not routed) |
| machine_failure_inversion | 180 | 1346 | 12 | 5.5 | 4 | 1511 | 125 | n/a (not routed) |
| raveninduction | 154 | 5212 | -2 | 12.0 | 1 | 4133 | 99 | n/a (not routed) |
| raveninduction_implication_pettachainer | 214 | 1130 | -34 | 6.0 | 1 | 1171 | 120 | n/a (not routed) |
| s0_w2_wmtm | 166 | 0 | nan | nan | 14 | 22574 | 23296 | n/a (not routed) |
| s0_w3_benchgen | 783 | 72460 | 43 | 7.0 | 3 | 69910 | 355 | 1.05 |
| smokes | 112 | 14641 | -79 | 171.0 | 1 | 16619 | 279 | n/a (not routed) |
| stationops_fold_inverse | 153 | 638 | -43 | 168.3 | 3 | 516 | 591 | n/a (not routed) |
| toothbrush | 140 | 1134 | 23 | -22.0 | 1 | 1089 | 104 | 1.29 |
| base_rate_acceptance_game_pettachainer | 109 | 6481 | 664 | nan | 0 | 6850 | 6593 | 25.64 |

Cold detail: export_py_ms (python export_kb3 inside sigcache MISS), cexport = in-process C export (0014) run minus empty run:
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
  base_rate_acceptance_game_pettachainer export_py=96.0 cexport_run=29 empty=7 sig_hit=75 (inner 40.9)
