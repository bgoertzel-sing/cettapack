| arm | runs (ms) | median ms | speedup vs chainer b100 |
|---|---|---|---|
| chainer | 19519 19002 18810 | 19002 | 1.00x |
| native_iv | 15 14 14 | 14 | 1357x |
| native_tv | 10 10 10 | 10 | 1900x |

structural check: 9 runs, 0 BAD

| variant | Cs export ms | Vs oracle+emit+replay ms | Di lookup ms | Tij kernel ms (all 14 queries) | warm E ms | break-even K |
|---|---|---|---|---|---|---|
| s0_w2_wmtm | 495 | 761 (39 + 51 + 671) | 1 | 7 | 14 | 0.066 |
|  verdicts | P3A_REPLAY ACCEPT |
| p4a_w2_exact | 459 | 162 (40 + 57 + 65) | 1 | 1 | 10 | 0.033 |
|  verdicts | P3A_REPLAY ACCEPT |

| warm-path step (fresh process, 20 reps) | median ms | min | max |
|---|---|---|---|
| sh_start | 0.0 | 0 | 1 |
| tcc_lookup | 2.0 | 2 | 3 |
| kernel_serve_iv | 7.0 | 7 | 7 |
| kernel_serve_tv | 1.0 | 1 | 1 |
| serve_iv_total | 15.0 | 14 | 15 |
| serve_tv_total | 10.0 | 10 | 11 |

kernel profile (one run, cumulative us): parse_us=708.0 exact_eval_us=762.8 ladder_and_print_us=6020.1
