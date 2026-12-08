| arm | runs (ms) | median ms | speedup vs chainer b100 |
|---|---|---|---|
| chainer | 19292 19894 19345 | 19345 | 1.00x |
| native_iv | 21 20 21 | 21 | 921x |
| native_tv | 14 13 14 | 14 | 1382x |

structural check: 9 runs, 0 BAD

| variant | Cs export ms | Vs oracle+emit+replay ms | Di lookup ms | Tij kernel ms (all 14 queries) | warm E ms | break-even K |
|---|---|---|---|---|---|---|
| s0_w2_wmtm | 503 | 1162 (41 + 76 + 1045) | 2 | 12 | 21 | 0.086 |
|  verdicts | P3A_REPLAY ACCEPT |
| p4a_w2_exact | 469 | 223 (41 + 86 + 96) | 2 | 2 | 14 | 0.036 |
|  verdicts | P3A_REPLAY ACCEPT |

| warm-path step (fresh process, 20 reps) | median ms | min | max |
|---|---|---|---|
| sh_start | 0.0 | 0 | 1 |
| tcc_lookup | 3.0 | 3 | 4 |
| kernel_serve_iv | 12.0 | 11 | 24 |
| kernel_serve_tv | 2.0 | 2 | 3 |
| serve_iv_total | 21.0 | 20 | 24 |
| serve_tv_total | 14.0 | 13 | 16 |

kernel profile (one run, cumulative us): parse_us=1926.1 exact_eval_us=2036.5 ladder_and_print_us=12979.9
