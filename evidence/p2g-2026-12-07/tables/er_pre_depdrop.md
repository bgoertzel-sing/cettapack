## Working covered edits (lineage: each version answered from the previous version's stored capture)

First answer = COLD cold_wall_ms (key miss to printed answer). Warm = median of 3 runs of the replay a HIT serves: P2E's capture-built replay, P2G's put replay (rebuilt from the version's full capture when rebuild=ok), and the synthesized answer replay (what P2F stored and served). put==P2E: the put replay equals P2E's replay byte for byte once each run's state dir is normalized.

| program | v | deleted form | working | P2G path | P2E first ms | P2G first ms | ratio | first==plain | rebuild | put | warm P2E ms | warm put ms | put/P2E | put==P2E replay | warm synth ms | rounds HIT | gates PASS | FINAL | probe after answer | gen ms (inc) | gen identity |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| existential_residual | v1 | 2 rule | yes | P2F | 638 | 323 | 2.0x | EQ | ok | rebuild | 183 | 169 | 0.92 | yes | 178 | 3/3 | 3/3 | routed | NOREPLAY | 45 (inc) | SAME |
| existential_residual | v2 | 8 rule | yes | P2F | 633 | 287 | 2.2x | EQ | ok | rebuild | 142 | 156 | 1.10 | yes | 138 | 3/3 | 3/3 | routed | NOREPLAY | 44 (inc) | SAME |
| existential_residual | v3 | 6 fact | yes | P2F | 563 | 292 | 1.9x | EQ | ok | rebuild | 138 | 154 | 1.12 | yes | 142 | 3/3 | 3/3 | routed | NOREPLAY | 46 (inc) | SAME |
| existential_residual | v4 | 15 fact | yes | P2F | 498 | 417 | 1.2x | EQ | ok | rebuild | 156 | 152 | 0.97 | yes | 139 | 3/3 | 3/3 | routed | NOREPLAY | 70 (inc) | SAME |
| existential_residual | v5 | 1 fact | yes | P2F | 520 | 346 | 1.5x | EQ | ok | rebuild | 164 | 137 | 0.84 | yes | 136 | 3/3 | 3/3 | routed | NOREPLAY | 44 (inc) | SAME |
| existential_residual | v6 | 4 fact | yes | P2F | 440 | 387 | 1.1x | MISMATCH | killed | - | 311 | 2 | 0.01 | no | 238 | 0/3 | 3/3 | chainer | NOREPLAY | 45 (inc) | DIFF |
| existential_residual | v7 | 5 fact | yes | P2F | 389 | 374 | 1.0x | MISMATCH | killed | - | 298 | 2 | 0.01 | no | 230 | 0/3 | 3/3 | chainer | KEEP | 45 (inc) | DIFF |
| existential_residual | v8 | 7 rule | yes | P2F | 249 | 285 | 0.9x | EQ | ok | rebuild | 126 | 140 | 1.11 | yes | 146 | 3/3 | 3/3 | chainer | KEEP | 47 (inc) | SAME |
| existential_residual | v9 | 3 fact | yes | P2F | 257 | 273 | 0.9x | EQ | ok | rebuild | 141 | 130 | 0.92 | yes | 141 | 3/3 | 3/3 | chainer | KEEP | 43 (inc) | SAME |
| existential_residual | v10 | 14 fact | yes | P2F | 263 | 243 | 1.1x | EQ | ok | rebuild | 115 | 107 | 0.93 | yes | 120 | 3/3 | 3/3 | chainer | KEEP | 43 (inc) | SAME |

### Per program (working covered edits only)

| program | versions | P2F-served | P2E first median ms | P2G first median ms | median ratio | warm put/P2E median | worst put/P2E | routing after EQ (rounds measured) | first==plain |
|---|---|---|---|---|---|---|---|---|---|
| existential_residual | 10 | 10 | 469 | 308 | 1.2x | 0.93 | 1.12 | 5 routed (HIT in every round), 0 kept by the cost gate, 0 no native answer possible | 8/10 |

all: 10 working covered edits measured (10 P2F-served); 0 versions not classified working (listed above with working=NO)

## Broken-program edits (covered by fe_check, the plain run exits non-zero: the program's own test fails). Not speedups on working programs.

| program | deleted form | plain rc | P2E capture rc | P2E state | P2E first ms | P2G path | P2G first ms | ratio | P2G state |
|---|---|---|---|---|---|---|---|---|---|

## Candidates tried by the rule (gen.tsv verdicts)

| program | working | working_unchecked | broken | reject_not_covered |
|---|---|---|---|---|
| existential_residual | 10 | 0 | 0 | 0 |

checks: FAIL
- existential_residual v6: P2F-served first answer verify=MISMATCH (wrong answer printed)
- existential_residual v6: GENINC_IDENTITY DIFF
- existential_residual v7: P2F-served first answer verify=MISMATCH (wrong answer printed)
- existential_residual v7: GENINC_IDENTITY DIFF
