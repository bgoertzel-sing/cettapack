## Working covered edits (lineage: each version answered from the previous version's stored capture)

First answer = COLD cold_wall_ms (key miss to printed answer). Warm = median of 3 runs of the replay a HIT serves: P2E's capture-built replay, P2G's put replay (rebuilt from the version's full capture when rebuild=ok), and the synthesized answer replay (what P2F stored and served). put==P2E: the put replay equals P2E's replay byte for byte once each run's state dir is normalized.

| program | v | deleted form | working | P2G path | P2E first ms | P2G first ms | ratio | first==plain | rebuild | put | warm P2E ms | warm put ms | put/P2E | put==P2E replay | warm synth ms | rounds HIT | gates PASS | FINAL | probe after answer | gen ms (inc) | gen identity |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| s0_w3_benchgen | v1 | 1935 fact | yes | P2F | 97445 | 79993 | 1.2x | EQ | ok | rebuild | 371 | 510 | 1.37 | yes | 56256 | 3/3 | 3/3 | routed | NOREPLAY | 116 (inc) | SAME |
| s0_w3_benchgen | v2 | 2043 fact | yes | P2F | 79122 | 72384 | 1.1x | EQ | ok | rebuild | 341 | 335 | 0.98 | yes | 51936 | 3/3 | 3/3 | routed | NOREPLAY | 114 (inc) | SAME |
| s0_w3_benchgen | v3 | 2310 fact | yes | P2F | 77877 | 75310 | 1.0x | EQ | ok | rebuild | 343 | 355 | 1.03 | yes | 66748 | 3/3 | 3/3 | routed | NOREPLAY | 112 (inc) | SAME |
| s0_w3_benchgen | v4 | 612 fact | yes | P2F | 79279 | 80208 | 1.0x | EQ | ok | rebuild | 317 | 345 | 1.09 | yes | 52236 | 3/3 | 3/3 | routed | NOREPLAY | 110 (inc) | SAME |
| s0_w3_benchgen | v5 | 415 rule | yes | P2F | 81137 | 76330 | 1.1x | EQ | ok | rebuild | 328 | 580 | 1.77 | yes | 61282 | 3/3 | 3/3 | routed | NOREPLAY | 66 (inc) | SAME |

### Per program (working covered edits only)

| program | versions | P2F-served | P2E first median ms | P2G first median ms | median ratio | warm put/P2E median | worst put/P2E | routing after EQ (rounds measured) | first==plain |
|---|---|---|---|---|---|---|---|---|---|
| s0_w3_benchgen | 5 | 5 | 79279 | 76330 | 1.1x | 1.09 | 1.77 | 5 routed (HIT in every round), 0 kept by the cost gate, 0 no native answer possible | 5/5 |

all: 5 working covered edits measured (5 P2F-served); 0 versions not classified working (listed above with working=NO)

## Broken-program edits (covered by fe_check, the plain run exits non-zero: the program's own test fails). Not speedups on working programs.

| program | deleted form | plain rc | P2E capture rc | P2E state | P2E first ms | P2G path | P2G first ms | ratio | P2G state |
|---|---|---|---|---|---|---|---|---|---|

## Candidates tried by the rule (gen.tsv verdicts)

| program | working | working_unchecked | broken | reject_not_covered |
|---|---|---|---|---|
| s0_w3_benchgen | 5 | 0 | 0 | 0 |

checks: OK
