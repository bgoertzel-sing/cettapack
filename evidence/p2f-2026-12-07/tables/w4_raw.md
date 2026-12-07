## Covered edits (fe_check covered): first-answer time, P2E cold path vs P2F (ms, key miss to printed answer)

| set | covered | took P2F path | P2E median | P2E worst | P2F median | P2F worst | median ratio | CPU before answer P2E / P2F (median ms) | verify EQ | first answer == plain | HIT before EQ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| s1_w4 (capture arm on 1) | 3 | 3 | 2037753 | 2037753 | 25504 | 30205 | 81.7x | 2033420 / 25350 | 3/3 | 3/3 | 0 |

all sets: covered 3, took the P2F path (capture skipped) 3, verification EQ 3, first answer == plain 3, HIT before EQ 0

## Not covered (or no P2F path): P2E router vs P2F router (flag on; goes the P2E cold path), first-answer ms

| set | edits | P2E median | P2E worst | P2F-router median | P2F-router worst | median of per-edit ratio P2F/P2E | answers == plain |
|---|---|---|---|---|---|---|---|

## P2F path steps (covered edits that took it): medians in ms

| set | n | key+export | fe_check | proofs+gen_lazy | synth | mk_replay | replay run (answer) | first answer | cap hit / tvpatch / compile | unmatched queries | writer lines dropped | cap lines == real capture | replay == capture-built replay |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| s1_w4 | 3 | 3774 | 16 | 7142 | 4761 | 2368 | 3619 | 25504 | 119758 / 2 / 0 | 1 | 0 | 1 EQ / 1 compared | 0 EQ / 1 compared |

rows needing attention: 0

fe_check verdict differs from v2 verdicts_r2.tsv: 0
