## Working covered edits (lineage: each version answered from the previous version's stored capture)

First answer = COLD cold_wall_ms (key miss to printed answer). Warm = median of 3 runs of the replay a HIT serves: P2E's capture-built replay, P2G's put replay (rebuilt from the version's full capture when rebuild=ok), and the synthesized answer replay (what P2F stored and served). put==P2E: the put replay equals P2E's replay byte for byte once each run's state dir is normalized.

| program | v | deleted form | working | P2G path | P2E first ms | P2G first ms | ratio | first==plain | rebuild | put | warm P2E ms | warm put ms | put/P2E | put==P2E replay | warm synth ms | rounds HIT | gates PASS | FINAL | probe after answer | gen ms (inc) | gen identity |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| existential_residual | v1 | 2 rule | yes | P2F | 623 | 330 | 1.9x | EQ | ok | rebuild | 177 | 174 | 0.98 | yes | 165 | 3/3 | 3/3 | routed | NOREPLAY | 46 (inc) | SAME |
| existential_residual | v2 | 8 rule | yes | P2F | 600 | 299 | 2.0x | EQ | ok | rebuild | 148 | 142 | 0.96 | yes | 141 | 3/3 | 3/3 | routed | NOREPLAY | 45 (inc) | SAME |
| existential_residual | v3 | 6 fact | yes | P2F | 566 | 540 | 1.0x | EQ | ok | rebuild | 142 | 151 | 1.06 | yes | 435 | 3/3 | 3/3 | routed | NOREPLAY | 42 (inc) | SAME |
| existential_residual | v4 | 15 fact | yes | P2F | 605 | 400 | 1.5x | EQ | ok | rebuild | 150 | 140 | 0.93 | yes | 337 | 3/3 | 3/3 | routed | NOREPLAY | 42 (inc) | SAME |
| existential_residual | v5 | 1 fact | yes | P2F | 518 | 285 | 1.8x | EQ | ok | rebuild | 158 | 148 | 0.94 | yes | 151 | 3/3 | 3/3 | routed | NOREPLAY | 44 (inc) | SAME |
| existential_residual | v6 | 4 fact | yes | P2F | 452 | 437 | 1.0x | EQ | ok | rebuild | 269 | 301 | 1.12 | yes | 284 | 0/3 | 3/3 | chainer: after probation (cost) | NOREPLAY | 46 (inc) | SAME |
| existential_residual | v7 | 5 fact | yes | P2F | 418 | 390 | 1.1x | EQ | ok | rebuild | 273 | 280 | 1.03 | yes | 273 | 0/3 | 3/3 | chainer: after probation (cost) | NOREPLAY | 42 (inc) | SAME |
| existential_residual | v8 | 7 rule | yes | P2F | 365 | 269 | 1.4x | EQ | ok | rebuild | 140 | 127 | 0.91 | yes | 138 | 0/3 | 3/3 | chainer: before probation (no native answer possible) | NOREPLAY | 50 (inc) | SAME |
| existential_residual | v9 | 3 fact | yes | P2F | 271 | 251 | 1.1x | EQ | ok | rebuild | 131 | 124 | 0.95 | yes | 127 | 0/3 | 3/3 | chainer: before probation (no native answer possible) | NOREPLAY | 42 (inc) | SAME |
| existential_residual | v10 | 14 fact | yes | P2F | 260 | 250 | 1.0x | EQ | ok | rebuild | 135 | 116 | 0.86 | yes | 115 | 0/3 | 3/3 | chainer: before probation (no native answer possible) | NOREPLAY | 46 (inc) | SAME |
| base_rate_acceptance_game_pettachainer | v1 | 19 fact | yes | P2F | 7100 | 6580 | 1.1x | EQ | ok | rebuild | 5804 | 6192 | 1.07 | yes | 5877 | 0/3 | 3/3 | chainer: before probation (no native answer possible) | NOREPLAY | 38 (inc) | SAME |
| base_rate_acceptance_game_pettachainer | v2 | 66 fact | yes | P2F | 6602 | 6580 | 1.0x | EQ | ok | rebuild | 5712 | 5791 | 1.01 | yes | 5955 | 0/3 | 3/3 | chainer: before probation (no native answer possible) | NOREPLAY | 38 (inc) | SAME |
| base_rate_acceptance_game_pettachainer | v3 | 44 fact | yes | P2F | 6306 | 7015 | 0.9x | EQ | ok | rebuild | 5652 | 5807 | 1.03 | yes | 5580 | 0/3 | 3/3 | chainer: before probation (no native answer possible) | NOREPLAY | 38 (inc) | SAME |
| base_rate_acceptance_game_pettachainer | v4 | 29 fact | yes | P2F | 7949 | 10177 | 0.8x | EQ | ok | rebuild | 7352 | 7124 | 0.97 | yes | 7757 | 0/3 | 3/3 | chainer: before probation (no native answer possible) | NOREPLAY | 69 (inc) | SAME |
| base_rate_acceptance_game_pettachainer | v5 | 71 fact | yes | P2F | 7555 | 10598 | 0.7x | EQ | ok | rebuild | 6781 | 7024 | 1.04 | yes | 7165 | 0/3 | 3/3 | chainer: before probation (no native answer possible) | NOREPLAY | 70 (inc) | SAME |
| base_rate_acceptance_game_pettachainer | v6 | 52 fact | yes | P2F | 9702 | 7134 | 1.4x | EQ | ok | rebuild | 6425 | 8157 | 1.27 | yes | 7396 | 0/3 | 3/3 | chainer: before probation (no native answer possible) | NOREPLAY | 47 (inc) | SAME |
| base_rate_acceptance_game_pettachainer | v7 | 59 fact | yes | P2F | 9829 | 8750 | 1.1x | EQ | ok | rebuild | 6810 | 7407 | 1.09 | yes | 6604 | 0/3 | 3/3 | chainer: before probation (no native answer possible) | NOREPLAY | 65 (inc) | SAME |
| base_rate_acceptance_game_pettachainer | v8 | 51 fact | yes | P2F | 6973 | 8225 | 0.8x | EQ | ok | rebuild | 6619 | 7256 | 1.10 | yes | 6366 | 0/3 | 3/3 | chainer: before probation (no native answer possible) | NOREPLAY | 42 (inc) | SAME |
| base_rate_acceptance_game_pettachainer | v9 | 31 fact | yes | P2F | 9322 | 9105 | 1.0x | EQ | ok | rebuild | 6360 | 7038 | 1.11 | yes | 7625 | 0/3 | 3/3 | chainer: before probation (no native answer possible) | NOREPLAY | 64 (inc) | SAME |
| base_rate_acceptance_game_pettachainer | v10 | 68 fact | yes | P2F | 6202 | 9645 | 0.6x | EQ | ok | rebuild | 5839 | 5986 | 1.03 | yes | 6101 | 0/3 | 3/3 | chainer: before probation (no native answer possible) | NOREPLAY | 75 (inc) | SAME |
| base_rate_acceptance_game_pettachainer | v11 | 67 fact | yes | P2F | 6447 | 6624 | 1.0x | EQ | ok | rebuild | 5933 | 5849 | 0.99 | yes | 6287 | 0/3 | 3/3 | chainer: before probation (no native answer possible) | NOREPLAY | 41 (inc) | SAME |
| base_rate_acceptance_game_pettachainer | v12 | 73 fact | yes | P2F | 7897 | 7572 | 1.0x | EQ | ok | rebuild | 6277 | 6109 | 0.97 | yes | 6632 | 0/3 | 3/3 | chainer: before probation (no native answer possible) | NOREPLAY | 39 (inc) | SAME |
| base_rate_acceptance_game_pettachainer | v13 | 36 fact | yes | P2F | 7598 | 7855 | 1.0x | EQ | ok | rebuild | 6113 | 6566 | 1.07 | yes | 6398 | 0/3 | 3/3 | chainer: before probation (no native answer possible) | NOREPLAY | 70 (inc) | SAME |
| base_rate_acceptance_game_pettachainer | v14 | 77 fact | yes | P2F | 9343 | 8795 | 1.1x | EQ | ok | rebuild | 6652 | 7022 | 1.06 | yes | 6448 | 0/3 | 3/3 | chainer: before probation (no native answer possible) | NOREPLAY | 72 (inc) | SAME |
| stationops_fold_inverse | v1 | 7 fact | yes | P2F | 1155 | 1224 | 0.9x | EQ | ok | rebuild | 764 | 574 | 0.75 | yes | 564 | 0/3 | 3/3 | chainer: before probation (no native answer possible) | NOREPLAY | 78 (inc) | SAME |
| s0_w3_benchgen | v1 | 1935 fact | yes | P2F | 97445 | 79993 | 1.2x | EQ | ok | rebuild | 371 | 510 | 1.37 | yes | 56256 | 3/3 | 3/3 | routed | NOREPLAY | 116 (inc) | SAME |
| s0_w3_benchgen | v2 | 2043 fact | yes | P2F | 79122 | 72384 | 1.1x | EQ | ok | rebuild | 341 | 335 | 0.98 | yes | 51936 | 3/3 | 3/3 | routed | NOREPLAY | 114 (inc) | SAME |
| s0_w3_benchgen | v3 | 2310 fact | yes | P2F | 77877 | 75310 | 1.0x | EQ | ok | rebuild | 343 | 355 | 1.03 | yes | 66748 | 3/3 | 3/3 | routed | NOREPLAY | 112 (inc) | SAME |
| s0_w3_benchgen | v4 | 612 fact | yes | P2F | 79279 | 80208 | 1.0x | EQ | ok | rebuild | 317 | 345 | 1.09 | yes | 52236 | 3/3 | 3/3 | routed | NOREPLAY | 110 (inc) | SAME |
| s0_w3_benchgen | v5 | 415 rule | yes | P2F | 81137 | 76330 | 1.1x | EQ | ok | rebuild | 328 | 580 | 1.77 | yes | 61282 | 3/3 | 3/3 | routed | NOREPLAY | 66 (inc) | SAME |
| s1_w4 | v1 | 20582 fact | yes | P2F | 1828707 | 21858 | 83.7x | EQ | ok | rebuild | 3219 | 4357 | 1.35 | yes | 3923 | 0/0 | 0/0 | cold_only | NOREPLAY | 544 (inc) | SAME |
| s1_w4 | v2 | 25364 fact | yes | P2F | - | 23555 | - | EQ | ok | rebuild | - | 3962 | - | - | 3026 | 0/0 | 0/0 | cold_only | NOREPLAY | 315 (inc) | SAME |
| s1_w4 | v3 | 33242 fact | yes | P2F | - | 19483 | - | EQ | ok | rebuild | - | 2853 | - | - | 2916 | 0/0 | 0/0 | cold_only | NOREPLAY | 315 (inc) | SAME |

### Per program (working covered edits only)

| program | versions | P2F-served | P2E first median ms | P2G first median ms | median ratio | warm put/P2E median | worst put/P2E | routing after EQ (rounds measured) | first==plain |
|---|---|---|---|---|---|---|---|---|---|
| base_rate_acceptance_game_pettachainer | 14 | 14 | 7576 | 8040 | 1.0x | 1.05 | 1.27 | 0 routed (HIT in every round), 0 kept by the cost gate, 14 no native answer possible | 14/14 |
| existential_residual | 10 | 10 | 485 | 314 | 1.2x | 0.95 | 1.12 | 5 routed (HIT in every round), 2 kept by the cost gate, 3 no native answer possible | 10/10 |
| s0_w3_benchgen | 5 | 5 | 79279 | 76330 | 1.1x | 1.09 | 1.77 | 5 routed (HIT in every round), 0 kept by the cost gate, 0 no native answer possible | 5/5 |
| s1_w4 | 3 | 3 | 1828707 | 21858 | 83.7x | 1.35 | 1.35 | cold path only (w4: no warm rounds) | 3/3 |
| stationops_fold_inverse | 1 | 1 | 1155 | 1224 | 0.9x | 0.75 | 0.75 | 0 routed (HIT in every round), 0 kept by the cost gate, 1 no native answer possible | 1/1 |

all: 33 working covered edits measured (33 P2F-served); 0 versions not classified working (listed above with working=NO)

## Broken-program edits (covered by fe_check, the plain run exits non-zero: the program's own test fails). Not speedups on working programs.

| program | deleted form | plain rc | P2E capture rc | P2E state | P2E first ms | P2G path | P2G first ms | ratio | P2G state |
|---|---|---|---|---|---|---|---|---|---|
| stationops_fold_inverse | 3 fact | 1 | 1 | REFUSED | 341 | P2F | 318 | 1.1x | EQ |
| stationops_fold_inverse | 9 rule | 1 | 1 | REFUSED | 393 | P2F | 380 | 1.0x | EQ |
| direct | 3 rule | 1 | 1 | REFUSED | 588 | P2F | 305 | 1.9x | EQ |
| direct | 4 fact | 1 | 1 | REFUSED | 430 | P2F | 394 | 1.1x | EQ |
| smokes | 3 fact | 1 | 1 | REFUSED | 10361 | P2F | 235 | 44.1x | EQ |
| smokes | 5 fact | 1 | 1 | REFUSED | 11640 | P2F | 233 | 50.0x | EQ |
| toothbrush | 19 rule | 1 | 1 | REFUSED | 679 | P2F | 510 | 1.3x | EQ |
| toothbrush | 23 fact | 1 | 1 | REFUSED | 834 | P2F | 715 | 1.2x | EQ |
| machine_failure_inversion | 12 rule | 1 | 1 | REFUSED | 717 | P2F | 592 | 1.2x | EQ |
| machine_failure_inversion | 3 fact | 1 | 1 | REFUSED | 359 | P2F | 344 | 1.0x | EQ |
| raveninduction | 4 fact | 1 | 1 | REFUSED | 2023 | P2F | 1792 | 1.1x | EQ |
| raveninduction | 5 fact | 1 | 1 | REFUSED | 2060 | P2F | 1847 | 1.1x | EQ |
| raveninduction_implication_pettachainer | 7 rule | 1 | 1 | REFUSED | 753 | P2F | 705 | 1.1x | EQ |
| raveninduction_implication_pettachainer | 8 rule | 1 | 1 | REFUSED | 755 | P2F | 722 | 1.0x | EQ |
| deductionrevision | 1 fact | 1 | 1 | REFUSED | 1668 | P2F | 1602 | 1.0x | EQ |
| deductionrevision | 3 fact | 1 | 1 | REFUSED | 1497 | P2F | 1475 | 1.0x | EQ |
| flyingraven | 1 fact | 1 | 1 | REFUSED | 522 | P2F | 750 | 0.7x | EQ |
| flyingraven | 3 rule | 1 | 1 | REFUSED | 3941 | P2F | 3554 | 1.1x | EQ |

## Candidates tried by the rule (gen.tsv verdicts)

| program | working | working_unchecked | broken | reject_not_covered |
|---|---|---|---|---|
| base_rate_acceptance_game_pettachainer | 14 | 0 | 66 | 0 |
| deductionrevision | 0 | 0 | 8 | 0 |
| direct | 0 | 0 | 7 | 0 |
| existential_residual | 10 | 0 | 0 | 0 |
| flyingraven | 0 | 0 | 6 | 0 |
| machine_failure_inversion | 0 | 0 | 10 | 0 |
| raveninduction | 0 | 0 | 4 | 0 |
| raveninduction_implication_pettachainer | 0 | 0 | 4 | 0 |
| s0_w3_benchgen | 5 | 0 | 0 | 0 |
| s1_w4 | 0 | 3 | 0 | 0 |
| smokes | 0 | 0 | 10 | 0 |
| stationops_fold_inverse | 1 | 0 | 9 | 0 |
| toothbrush | 0 | 0 | 11 | 0 |

checks: OK
