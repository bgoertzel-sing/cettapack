## Working covered edits (lineage: each version answered from the previous version's stored capture)

First answer = COLD cold_wall_ms (key miss to printed answer). Warm = median of 3 runs of the replay a HIT serves: P2E's capture-built replay, P2G's put replay (rebuilt from the version's full capture when rebuild=ok), and the synthesized answer replay (what P2F stored and served). put==P2E: the put replay equals P2E's replay byte for byte once each run's state dir is normalized.

| program | v | deleted form | working | P2G path | P2E first ms | P2G first ms | ratio | first==plain | rebuild | put | warm P2E ms | warm put ms | put/P2E | put==P2E replay | warm synth ms | rounds HIT | gates PASS | FINAL | probe after answer | gen ms (inc) | gen identity |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| s0_w3_benchgen | v1 | 1935 fact | NO | P2F | - | 72428 | - | EQ | - | synth | - | 63310 | - | - | 60901 | 0/0 | 0/0 | cold_only | NOREPLAY | 73 (inc) | SAME |
| s0_w3_benchgen | v2 | 2043 fact | NO | P2F | - | 79800 | - | EQ | - | synth | - | 57686 | - | - | 71939 | 0/0 | 0/0 | cold_only | NOREPLAY | 112 (inc) | SAME |
| s0_w3_benchgen | v3 | 2310 fact | NO | P2F | - | 61947 | - | EQ | - | synth | - | 53002 | - | - | 52877 | 0/0 | 0/0 | cold_only | NOREPLAY | 76 (inc) | SAME |
| s0_w3_benchgen | v4 | 612 fact | NO | P2F | - | 63857 | - | EQ | - | synth | - | 52538 | - | - | 51076 | 0/0 | 0/0 | cold_only | NOREPLAY | 120 (inc) | SAME |

### Per program (working covered edits only)

| program | versions | P2F-served | P2E first median ms | P2G first median ms | median ratio | warm put/P2E median | worst put/P2E | routing after EQ (rounds measured) | first==plain |
|---|---|---|---|---|---|---|---|---|---|
| s0_w3_benchgen | 0 | - | - | - | - | - | - | - | - |

all: 0 working covered edits measured (0 P2F-served); 4 versions not classified working (listed above with working=NO)

## Broken-program edits (covered by fe_check, the plain run exits non-zero: the program's own test fails). Not speedups on working programs.

| program | deleted form | plain rc | P2E capture rc | P2E state | P2E first ms | P2G path | P2G first ms | ratio | P2G state |
|---|---|---|---|---|---|---|---|---|---|

## Candidates tried by the rule (gen.tsv verdicts)

| program | working | working_unchecked | broken | reject_not_covered |
|---|---|---|---|---|
| s0_w3_benchgen | 4 | 0 | 0 | 0 |

checks: OK
