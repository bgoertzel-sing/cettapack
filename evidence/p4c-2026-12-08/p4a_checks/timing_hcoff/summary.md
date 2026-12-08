| arm | runs (ms) | median ms | speedup vs chainer b100 |
|---|---|---|---|
| chainer | 19761 18971 18869 | 18971 | 1.00x |
| native_iv | 23 23 21 | 23 | 825x |
| native_tv | 15 15 13 | 15 | 1265x |

structural check: 9 runs, 0 BAD

| variant | Cs export ms | Vs oracle+emit+replay ms | Di lookup ms | Tij kernel ms (all 14 queries) | warm E ms | break-even K |
|---|---|---|---|---|---|---|
| s0_w2_wmtm | 474 | 1151 (39 + 68 + 1044) | 2 | 11 | 23 | 0.086 |
|  verdicts | P3A_REPLAY ACCEPT |
| p4a_w2_exact | 509 | 214 (39 + 79 + 96) | 2 | 2 | 15 | 0.038 |
|  verdicts | P3A_REPLAY ACCEPT |

| warm-path step (fresh process, 20 reps) | median ms | min | max |
|---|---|---|---|
| sh_start | 0.0 | 0 | 1 |
| tcc_lookup | 3.0 | 3 | 3 |
| kernel_serve_iv | 12.0 | 11 | 13 |
| kernel_serve_tv | 2.0 | 2 | 3 |
| serve_iv_total | 20.0 | 20 | 21 |
| serve_tv_total | 13.0 | 13 | 14 |

kernel profile (one run, cumulative us): parse_us=1696.1 exact_eval_us=1806.8 ladder_and_print_us=11601.5
