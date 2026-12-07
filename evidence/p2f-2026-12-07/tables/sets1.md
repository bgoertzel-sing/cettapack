## Covered edits (fe_check covered): first-answer time, P2E cold path vs P2F (ms, key miss to printed answer)

| set | covered | took P2F path | P2E median | P2E worst | P2F median | P2F worst | median ratio | CPU before answer P2E / P2F (median ms) | verify EQ | first answer == plain | HIT before EQ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| base_rate_acceptance_game_pettachainer | 3 | 3 | 6436 | 6495 | 5760 | 6773 | 1.0x | 6370 / 5689 | 3/3 | 3/3 | 0 |
| deductionrevision | 2 | 2 | 2060 | 2491 | 1966 | 2438 | 1.1x | 1984 / 1895 | 2/2 | 2/2 | 0 |
| direct | 7 | 7 | 416 | 606 | 194 | 278 | 2.1x | 350 / 120 | 7/7 | 7/7 | 0 |
| existential_residual | 12 | 12 | 1368 | 1813 | 792 | 913 | 1.8x | 1295 / 705 | 10/12 | 10/12 | 0 |
| flyingraven | 2 | 2 | 3116 | 3591 | 2980 | 3592 | 1.1x | 3039 / 2889 | 2/2 | 2/2 | 0 |
| machine_failure_inversion | 14 | 14 | 922 | 1370 | 350 | 558 | 2.1x | 850 / 265 | 12/14 | 12/14 | 0 |
| raveninduction | 6 | 6 | 2247 | 4380 | 195 | 199 | 11.7x | 2169 / 120 | 4/6 | 4/6 | 0 |
| raveninduction_implication_pettachainer | 3 | 3 | 726 | 760 | 237 | 327 | 3.1x | 660 / 169 | 3/3 | 3/3 | 0 |
| s0_w3_benchgen | 14 | 14 | 68335 | 82103 | 52273 | 65723 | 1.3x | 68185 / 52180 | 14/14 | 14/14 | 0 |
| smokes | 9 | 9 | 9514 | 22706 | 216 | 634 | 44.3x | 9450 / 150 | 9/9 | 9/9 | 0 |
| stationops_fold_inverse | 3 | 3 | 418 | 657 | 378 | 658 | 1.1x | 350 / 290 | 3/3 | 3/3 | 0 |
| toothbrush | 14 | 14 | 1218 | 1757 | 411 | 929 | 2.7x | 1140 / 340 | 14/14 | 14/14 | 0 |

all sets: covered 89, took the P2F path (capture skipped) 89, verification EQ 83, first answer == plain 83, HIT before EQ 0

## Not covered (or no P2F path): P2E router vs P2F router (flag on; goes the P2E cold path), first-answer ms

| set | edits | P2E median | P2E worst | P2F-router median | P2F-router worst | median of per-edit ratio P2F/P2E | answers == plain |
|---|---|---|---|---|---|---|---|
| deductionrevision | 1 | 2009 | 2009 | 1900 | 1900 | 0.946 | 1/1 |
| direct | 12 | 556 | 1099 | 497 | 920 | 1.004 | 12/12 |
| existential_residual | 7 | 1589 | 1706 | 1587 | 1796 | 1.017 | 7/7 |
| flyingraven | 1 | 4992 | 4992 | 4848 | 4848 | 0.971 | 1/1 |
| machine_failure_inversion | 6 | 1196 | 1294 | 1227 | 1688 | 1.004 | 6/6 |
| raveninduction | 9 | 3267 | 3912 | 3397 | 3697 | 0.999 | 9/9 |
| raveninduction_implication_pettachainer | 3 | 1391 | 1643 | 1511 | 1742 | 1.060 | 3/3 |
| s0_w3_benchgen | 7 | 67204 | 68060 | 67274 | 67995 | 1.001 | 7/7 |
| smokes | 12 | 15989 | 18923 | 15188 | 19451 | 0.995 | 12/12 |
| toothbrush | 7 | 1629 | 1862 | 1665 | 1914 | 1.019 | 7/7 |

## P2F path steps (covered edits that took it): medians in ms

| set | n | key+export | fe_check | proofs+gen_lazy | synth | mk_replay | replay run (answer) | first answer | cap hit / tvpatch / compile | unmatched queries | writer lines dropped | cap lines == real capture | replay == capture-built replay |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base_rate_acceptance_game_pettachainer | 3 | 2 | 1 | 46 | 25 | 18 | 5641 | 5760 | 0 / 0 / 0 | 0 | 0 | 1 EQ / 1 compared | 1 EQ / 1 compared |
| deductionrevision | 2 | 2 | 1 | 49 | 24 | 21 | 1841 | 1966 | 14 / 0 / 0 | 0 | 1 | 0 EQ / 0 compared | 0 EQ / 0 compared |
| direct | 7 | 2 | 1 | 49 | 23 | 19 | 76 | 194 | 42 / 0 / 0 | 0 | 0 | 0 EQ / 0 compared | 0 EQ / 0 compared |
| existential_residual | 12 | 2 | 1 | 50 | 25 | 19 | 662 | 792 | 108 / 5 / 0 | 0 | 20 | 12 EQ / 12 compared | 0 EQ / 12 compared |
| flyingraven | 2 | 2 | 1 | 70 | 27 | 22 | 2826 | 2980 | 10 / 0 / 0 | 0 | 4 | 0 EQ / 0 compared | 0 EQ / 0 compared |
| machine_failure_inversion | 14 | 2 | 1 | 50 | 24 | 19 | 225 | 350 | 128 / 5 / 0 | 2 | 0 | 2 EQ / 2 compared | 0 EQ / 2 compared |
| raveninduction | 6 | 2 | 1 | 48 | 22 | 19 | 76 | 195 | 20 / 0 / 0 | 2 | 0 | 2 EQ / 2 compared | 0 EQ / 2 compared |
| raveninduction_implication_pettachainer | 3 | 3 | 2 | 82 | 24 | 20 | 79 | 237 | 9 / 0 / 0 | 0 | 0 | 0 EQ / 0 compared | 0 EQ / 0 compared |
| s0_w3_benchgen | 14 | 53 | 2 | 569 | 506 | 244 | 50485 | 52273 | 55386 / 5 / 0 | 2 | 24 | 14 EQ / 14 compared | 0 EQ / 14 compared |
| smokes | 9 | 2 | 1 | 51 | 25 | 25 | 83 | 216 | 83 / 0 / 0 | 2 | 0 | 2 EQ / 2 compared | 0 EQ / 2 compared |
| stationops_fold_inverse | 3 | 2 | 1 | 52 | 25 | 19 | 254 | 378 | 18 / 1 / 0 | 0 | 0 | 1 EQ / 1 compared | 0 EQ / 1 compared |
| toothbrush | 14 | 2 | 1 | 52 | 25 | 21 | 215 | 411 | 142 / 4 / 1 | 2 | 0 | 2 EQ / 2 compared | 0 EQ / 2 compared |

rows needing attention: 6
- existential_residual 1 tv p2f=yes vs=MISMATCH verify=DIFF;DIFF correct=False probe=NOREPLAY
- existential_residual 4 tv p2f=yes vs=MISMATCH verify=DIFF;DIFF correct=False probe=NOREPLAY
- machine_failure_inversion 19 query_add p2f=yes vs=MISMATCH verify=DIFF;DIFF correct=False probe=NOREPLAY
- machine_failure_inversion 20 query_add p2f=yes vs=MISMATCH verify=DIFF;DIFF correct=False probe=NOREPLAY
- raveninduction 19 query_add p2f=yes vs=MISMATCH verify=DIFF;DIFF correct=False probe=NOREPLAY
- raveninduction 20 query_add p2f=yes vs=MISMATCH verify=DIFF;DIFF correct=False probe=NOREPLAY

fe_check verdict differs from v2 verdicts_r2.tsv: 10
- base_rate_acceptance_game_pettachainer 0 v2=not_covered here=covered ok
- base_rate_acceptance_game_pettachainer 9 v2=not_covered here=covered ok
- base_rate_acceptance_game_pettachainer 16 v2=not_covered here=covered ok
- deductionrevision 9 v2=not_covered here=covered ok
- deductionrevision 16 v2=not_covered here=covered ok
- flyingraven 9 v2=not_covered here=covered ok
- flyingraven 16 v2=not_covered here=covered ok
- stationops_fold_inverse 0 v2=not_covered here=covered ok
- stationops_fold_inverse 9 v2=not_covered here=covered ok
- stationops_fold_inverse 16 v2=not_covered here=covered ok
