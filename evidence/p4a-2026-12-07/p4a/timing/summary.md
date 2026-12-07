| arm | runs (ms) | median ms | speedup vs chainer b100 |
|---|---|---|---|
| chainer | 19354 19507 19574 | 19507 | 1.00x |
| native_iv | 12 11 12 | 12 | 1626x |
| native_tv | 9 9 9 | 9 | 2167x |

structural check: 9 runs, 0 BAD

| variant | Cs export ms | Vs oracle+emit+replay ms | Di lookup ms | Tij kernel ms (all 14 queries) | warm E ms | break-even K |
|---|---|---|---|---|---|---|
| s0_w2_wmtm | 470 | 387 (38 + 42 + 307) | 1 | 4 | 12 | 0.044 |
|  verdicts | P3A_REPLAY ACCEPT |
| p4a_w2_exact | 467 | 129 (39 + 42 + 48) | 1 | 1 | 9 | 0.031 |
|  verdicts | P3A_REPLAY ACCEPT |

| warm-path step (fresh process, 20 reps) | median ms | min | max |
|---|---|---|---|
| sh_start | 0.0 | 0 | 1 |
| tcc_lookup | 2.0 | 2 | 2 |
| kernel_serve_iv | 4.0 | 4 | 5 |
| kernel_serve_tv | 1.0 | 1 | 1 |
| serve_iv_total | 11.0 | 11 | 12 |
| serve_tv_total | 9.0 | 8 | 9 |

kernel profile (one run, cumulative us): parse_us=422.5 exact_eval_us=483.2 ladder_and_print_us=3534.3
