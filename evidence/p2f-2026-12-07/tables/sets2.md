## Covered edits (fe_check covered): first-answer time, P2E cold path vs P2F (ms, key miss to printed answer)

| set | covered | took P2F path | P2E median | P2E worst | P2F median | P2F worst | median ratio | CPU before answer P2E / P2F (median ms) | verify EQ | first answer == plain | HIT before EQ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| existential_residual | 5 | 0 | 1508 | 1813 | 1556 | 1584 | 1.0x | 1440 / 1470 | 0/0 | 5/5 | 0 |
| machine_failure_inversion | 7 | 0 | 995 | 1370 | 1042 | 1370 | 1.0x | 910 / 940 | 0/0 | 7/7 | 0 |
| raveninduction | 2 | 0 | 4360 | 4380 | 4378 | 4456 | 1.0x | 4285 / 4289 | 0/0 | 2/2 | 0 |
| s0_w3_benchgen | 7 | 0 | 68548 | 82103 | 68369 | 85011 | 1.0x | 68420 / 68200 | 0/0 | 7/7 | 0 |
| smokes | 2 | 0 | 22479 | 22706 | 22696 | 23211 | 1.0x | 22405 / 22605 | 0/0 | 2/2 | 0 |
| stationops_fold_inverse | 1 | 0 | 657 | 657 | 673 | 673 | 1.0x | 590 / 600 | 0/0 | 1/1 | 0 |
| toothbrush | 7 | 0 | 1460 | 1757 | 1516 | 1830 | 1.0x | 1380 / 1420 | 0/0 | 7/7 | 0 |

all sets: covered 31, took the P2F path (capture skipped) 0, verification EQ 0, first answer == plain 31, HIT before EQ 0

## Not covered (or no P2F path): P2E router vs P2F router (flag on; goes the P2E cold path), first-answer ms

| set | edits | P2E median | P2E worst | P2F-router median | P2F-router worst | median of per-edit ratio P2F/P2E | answers == plain |
|---|---|---|---|---|---|---|---|

## P2F path steps (covered edits that took it): medians in ms

| set | n | key+export | fe_check | proofs+gen_lazy | synth | mk_replay | replay run (answer) | first answer | cap hit / tvpatch / compile | unmatched queries | writer lines dropped | cap lines == real capture | replay == capture-built replay |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|

rows needing attention: 0

fe_check verdict differs from v2 verdicts_r2.tsv: 1
- stationops_fold_inverse 0 v2=not_covered here=covered ok
