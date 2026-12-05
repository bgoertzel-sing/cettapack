| workload | B chainer ms | E replay+sig ms | kernel x | gate (rounds) | routed-exact | router ms | router x | rcs plain/replay |
|---|---|---|---|---|---|---|---|---|
| base_rate_acceptance_game_pettachainer | 8295 | 8452 | 0.98 | PASS PASS PASS | no (cost) | 8338 | 0.99 | 0,0,0/0,0,0 |
| deductionrevision | 2969 | 227 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 3019 | 0.98 | 0,0,0/1,1,1 |
| direct | 673 | 103 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 675 | 1.00 | 0,0,0/1,1,1 |
| existential_residual | 2393 | 133 | 17.99 | PASS PASS PASS | yes | 133 | 17.99 | 0,0,0/0,0,0 |
| flyingraven | 11525 | 10585 | 1.09 | PASS PASS PASS | no (cost) | 11564 | 1.00 | 0,0,0/0,0,0 |
| machine_failure_inversion | 1515 | 212 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 1555 | 0.97 | 0,0,0/1,1,1 |
| raveninduction | 4798 | 155 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 4813 | 1.00 | 0,0,0/1,1,1 |
| raveninduction_implication_pettachainer | 878 | 101 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 880 | 1.00 | 0,0,0/1,1,1 |
| s0_w2_wmtm | 25219 | 32329 | 0.78 | PASS PASS PASS | no (cost) | 25222 | 1.00 | 0,0,0/0,0,0 |
| s0_w3_benchgen | 85127 | 393 | 216.61 | PASS PASS PASS | yes | 393 | 216.61 | 0,0,0/0,0,0 |
| smokes | 18995 | 311 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 19050 | 1.00 | 0,0,0/1,1,1 |
| stationops_fold_inverse | 812 | 996 | 0.82 | PASS PASS PASS | no (cost) | 863 | 0.94 | 0,0,0/0,0,0 |
| toothbrush | 1587 | 291 | 5.45 | PASS PASS PASS | yes | 291 | 5.45 | 0,0,0/0,0,0 |

Signature check in the router column: per-round sig_ms from accept.sh (C t_cc full key + replay sha since review 1)
Sum of medians: chainer 164786 ms, router 76796 ms -> 2.15x

| workload | Cs ms | Vs ms | Di ms | Tij ms/query | queries | B ms | E ms | K runs |
|---|---|---|---|---|---|---|---|---|
| base_rate_acceptance_game_pettachainer | 136 | 6670 | -651 | nan | 0 | 8295 | 8452 | n/a (not routed) |
| deductionrevision | 162 | 2169 | 38 | 10.0 | 2 | 2969 | 227 | n/a (not routed) |
| direct | 72 | 664 | 40 | -5.3 | 3 | 673 | 103 | n/a (not routed) |
| existential_residual | 162 | 2136 | -4 | 0.2 | 5 | 2393 | 133 | 1.02 |
| flyingraven | 163 | 9996 | -38 | 3494.0 | 3 | 11525 | 10585 | n/a (not routed) |
| machine_failure_inversion | 344 | 1291 | -53 | -1.8 | 4 | 1515 | 212 | n/a (not routed) |
| raveninduction | 215 | 6183 | -38 | 43.0 | 1 | 4798 | 155 | n/a (not routed) |
| raveninduction_implication_pettachainer | 71 | 880 | -8 | -1.0 | 1 | 878 | 101 | n/a (not routed) |
| s0_w2_wmtm | 155 | 0 | nan | nan | 14 | 25219 | 32329 | n/a (not routed) |
| s0_w3_benchgen | 1550 | 83788 | -63 | -83.0 | 3 | 85127 | 393 | 1.01 |
| smokes | 190 | 20233 | 34 | 67.0 | 1 | 18995 | 311 | n/a (not routed) |
| stationops_fold_inverse | 192 | 1006 | -64 | 271.0 | 3 | 812 | 996 | n/a (not routed) |
| toothbrush | 309 | 2714 | 62 | 61.0 | 1 | 1587 | 291 | 2.33 |

Cold detail: export_py_ms (python export_kb3 inside sigcache MISS), cexport = in-process C export (0014) run minus empty run:
  base_rate_acceptance_game_pettachainer export_py=123.6 cexport_run=29 empty=6 sig_hit=78 (inner 44.8)
  deductionrevision export_py=68.6 cexport_run=31 empty=6 sig_hit=74 (inner 42.4)
  direct export_py=85.7 cexport_run=28 empty=7 sig_hit=86 (inner 47.0)
  existential_residual export_py=169.8 cexport_run=27 empty=8 sig_hit=96 (inner 54.8)
  flyingraven export_py=83.5 cexport_run=88 empty=61 sig_hit=95 (inner 48.0)
  machine_failure_inversion export_py=164.4 cexport_run=164 empty=76 sig_hit=300 (inner 147.8)
  raveninduction export_py=68.5 cexport_run=119 empty=42 sig_hit=103 (inner 46.2)
  raveninduction_implication_pettachainer export_py=71.1 cexport_run=27 empty=5 sig_hit=84 (inner 41.5)
  s0_w2_wmtm export_py=1168.3 cexport_run=152 empty=38 sig_hit=98 (inner 62.6)
  s0_w3_benchgen export_py=993.2 cexport_run=56 empty=5 sig_hit=288 (inner 209.2)
  smokes export_py=370.0 cexport_run=30 empty=5 sig_hit=117 (inner 55.7)
  stationops_fold_inverse export_py=65.4 cexport_run=100 empty=65 sig_hit=100 (inner 60.5)
  toothbrush export_py=133.6 cexport_run=97 empty=60 sig_hit=113 (inner 79.9)
