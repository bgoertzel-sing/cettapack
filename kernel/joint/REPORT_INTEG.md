## Summary
Asked: put the joint tier into the 1a router (opt-in, with DECLINE fallback and route tags), pass evidence as structured items, and time ChainerGame end to end through CeTTa against master 33cca343.

Answer: all three are done and committed on hive/t-2026-12-06-cettapack-jsg-integrate (local; the deploy key is read-only). With JSG=1, the router (bench/sc1/accept/accept.sh) runs a recorded ChainerGame program as a CeTTa program. The joint tier runs inside the same process through SWI janus, and every answer prints with its route tag. Any other file is declined with the reason logged, then takes the unchanged 1a path. With the flag off, the 1a acceptance (RUNS=3, 13 files) gives all 210 outputs byte-identical to the v3.2 run, with the same router decisions. On 12 games (445 keys), every key took the jsg route, none were declined, coverage was 1.0 and learned_error at most 2.5e-16. Warm CeTTa runs took 3.5 s in total, against 110.8 s for master's timed suite section: 31.6x, or 7.9 vs 249 ms per key. Master itself misses the exact answer on 4 of the 12 games. The slowest step is the tier's start-up (`import pln`, mostly numpy): about 150 of ~276 ms per run. Structured evidence cuts lures l from 3.5-5.2 to 2.0-2.5 ms/query. Elsewhere it is within noise.

Open: a declined key reaches the CeTTa chainer, but the chainer returns no answer on ChainerGame keys, so the fallback is wired and counted but does not answer yet. Suggested next step: make numpy a lazy import (it is used in one function).

Supersedes: t-2026-12-06-cettapack-jsg-s5-fixes

# jsg-integrate: joint tier in the 1a router + structured evidence + end-to-end ChainerGame timing through CeTTa

## 1. Do 1: structured evidence (observe_items), commit 8c52557
`Kernel.observe_items` takes the round's evidence as structured items and renders the text lines only on demand. The
adapter uses it by default (JSG_ITEMS=0 restores the text path). The belief dump is byte-identical over 56 dumps, and
44 tests pass. Suite ms/query, 2 rounds each, lines -> items (items_bench.sh; out/integ/items_bench, out/integ/items_table.txt):

| game | lines ms/q | items ms/q | max err | cov |
|---|---|---|---|---|
| lures l | 3.50, 5.23 | 2.55, 2.05 | 6.6e-17 | 1.0 |
| lures m | 0.27, 0.73 | 0.14, 0.23 | 6.6e-17 | 1.0 |
| treewidth w10 | 0.40, 0.61 | 0.29, 0.48 | 4.0e-16 | 1.0 |
| explaining-away l | 0.29, 0.26 | 0.26, 0.26 | 7.4e-16 | 1.0 |
| shared-evidence l | 0.22, 0.22 | 0.20, 0.20 | 4.4e-17 | 1.0 |
| late-evidence l | 0.05, 0.05 | 0.05, 0.08 | 1.0e-17 | 1.0 |

The gain is on the evidence-heavy games: lures l drops from 3.5-5.2 to 2.0-2.5 ms/q. Elsewhere it is within noise.

## 2. Do 2: joint tier in the 1a router (opt-in), commits d1a7df5, 48ae7e6
- `bench/sc1/accept/accept.sh`, JSG=1 (default off). The router first runs `kernel/joint/e2e/route_prog.py` on the
  file. It accepts only a recorded ChainerGame program (compileadd/query/resolve shape). Any other file gets a
  DECLINE, logged with its reason (`ROUTE <file> jsg-decline why=...`), and takes the 1a path below unchanged. With
  JSG unset none of the new lines run.
- The routed program is a CeTTa program. Statements reach the joint tier in process through SWI janus
  (`e2e/jsg_route.pl` -> `e2e/jsg_tier.py` -> `pln.Kernel`, with MeTTa variables named in Prolog before py_call). Each
  key prints with its route tag: `(answer <key> jsg|bounded <p>)`. A key the tier declines goes to the chainer.
  `route_lib.metta` `jsg-fallback` compiles the deferred compileadds and then queries, and prints
  `(answer <key> chainer <why> <results>)`. A run with no declines never loads or compiles the chainer KB.
  `tier-stats` closes the run with counts per route.
- The DECLINE path is exercised by a test hook, JSG_FORCE_DECLINE=11, which declines every 11th key. Those keys
  reach the chainer and print the chainer tag. Finding (19:56): the CeTTa chainer image (b0e24f9b) returns () on
  ChainerGame keys at budget 16 and at budget 352, at about 15 s per query. So a declined key is counted, but the
  chainer gives it no answer.

Router run, JSG=1, RUNS=3 (out/integ/router_jsg; answers scored by the suite through cg_record:Replay):

| file | route | rc | ms r1/r2/r3 | tier-stats (r3) | learned_error | coverage |
|---|---|---|---|---|---|---|
| cg_ea_s_s1 (explaining-away s, seed 1) | jsg | 0 | 5223 (cold) / 148 / 156 | jsg=22 decline=0, tier 10 ms | 6.6e-17 | 1.0 |
| cg_lures_m_s1 (lures m, seed 1) | jsg | 0 | 235 / 355 / 279 | jsg=22 decline=0, tier 44 ms | 6.6e-17 | 1.0 |
| smokes (1a acceptance file) | jsg-decline (unrouted line) -> 1a path | 0 | 1a arms; GATE PASS r1-r3; all 15 outputs byte-identical to v3.2 | - | - | - |

Flag off: accept.sh with JSG unset, RUNS=3, on the 13 v3.2 acceptance files (out/integ/acc_off, check e2e/cmp_acc.sh). All 210 program outputs are byte-identical to the v3.2 reference run (tmp/scp1/v32/acc). Gate replay_vs_plain=PASS in all 39 file-rounds. The same 5 files are kept on the chainer, and the GATE/KEEP lines are identical. Router sum of medians: 141.2 s -> 44.2 s, 3.20x (v3.2 reported 2.99x at a different load).

## 3. Do 3: end-to-end ChainerGame timing through CeTTa vs master 33cca343
`e2e/run_e2e.sh` runs the whole chain. The suite drives `cg_record:Recorder`, which writes the game as a PeTTaChainer
program. `route_prog.py` makes the routed program. CeTTa runs it 3 times as fresh processes, timed. `answers.py`
collects the printed answers, and the suite scores them (`cg_record:Replay`). Master is the suite's own pettachainer
backend on PeTTa ee5cacb / SWI / python3.13 (tmp run_master.sh, the same game flags). The grid is 12 games at seed
1, load-gated (load1 < 8): `e2e/grid_e2e.sh`, table `out/integ/e2e/wall_table.md`.

| game | keys | routes | learned_error routed / master | routed warm ms (median r2,r3) | tier ms | master suite s | master ms/q | x vs master suite |
|---|---|---|---|---|---|---|---|---|
| explaining-away_m_s1 | 29 | jsg=29 | 2.5e-16 / 4.5e-02 | 262 | 20 | 12.40 | 388.897 | 47.2x |
| explaining-away_s_s1 | 22 | jsg=22 | 6.6e-17 / 5.8e-17 | 174 | 10 | 3.23 | 125.182 | 18.5x |
| interventions_m_s1 | 38 | jsg=38 | 3.8e-17 / 6.8e-02 | 444 | 55 | 13.39 | 308.158 | 30.1x |
| interventions_s_s1 | 32 | jsg=32 | 3.7e-17 / 3.4e-17 | 202 | 16 | 8.46 | 238.75 | 41.8x |
| late-evidence_m_s1 | 40 | jsg=40 | 1.3e-17 / 2.6e-16 | 455 | 48 | 8.66 | 161.875 | 19.0x |
| late-evidence_s_s1 | 20 | jsg=20 | 2.3e-17 / 3.6e-17 | 200 | 13 | 3.07 | 123.1 | 15.3x |
| lures_m_s1 | 22 | jsg=22 | 6.6e-17 / 5.8e-17 | 285 | 44 | 6.70 | 200.091 | 23.5x |
| lures_s_s1 | 22 | jsg=22 | 6.6e-17 / 5.8e-17 | 214 | 13 | 4.43 | 174.318 | 20.7x |
| shared-evidence_m_s1 | 40 | jsg=40 | 4.5e-17 / 4.7e-17 | 293 | 46 | 9.73 | 190.825 | 33.2x |
| shared-evidence_s_s1 | 20 | jsg=20 | 2.1e-17 / 2.4e-17 | 338 | 16 | 3.18 | 124.7 | 9.4x |
| treewidth_w3_s1 | 60 | jsg=60 | 5.0e-17 / 2.2e-01 | 244 | 53 | 17.39 | 254.733 | 71.3x |
| treewidth_w5_s1 | 100 | jsg=100 | 4.8e-17 / 2.2e-01 | 396 | 84 | 20.11 | 116.96 | 50.7x |

Totals over the 12 games (445 keys): routed warm 3.51 s (7.9 ms per key, of which the tier is 0.42 s), against
master suite 110.75 s (249 ms per key): **31.6x**. The master process (imports + PeTTa/SWI load + game) totals 441 s:
125.7x. All 445 keys route jsg with 0 declines. Coverage is 1.0 and learned_error <= 2.5e-16 on every game. Master
misses the exact answer on 4 games (learned_error 4.5e-2 explaining-away m, 6.8e-2 interventions m, 0.22 treewidth
w3 and w5) at 16 steps per query. Cold first reps (page cache) reach 1.8-12.9 s and are listed in wall_table.md, not
counted. Not timed: recording (the suite itself) and route_prog.py (python, once per program; 116 ms for lures m, 4382 lines).

Fairness note: the routed wall is a whole CeTTa process. The master suite column is only the suite's timed section
of an already-loaded process, so 31.6x is the conservative figure.

## 4. Slowest step (out/integ/prof, lures m, 5 fresh processes, medians)
| program | what it adds | ms |
|---|---|---|
| p0 `!(+ 1 1)` | CeTTa start | 7 |
| p1 consult jsg_route.pl + import route_lib + jsg-stats | SWI janus + python3.13 init + `import pln` | 160 |
| p2b p1 + the 1323 jsg-pending facts | loading the deferred statements | 159 (noise) |
| p2 full program without the asks | rules/tell/observe py_calls (tier 0.04 s) | 254 |
| p3 full program | + 20 rounds of asks | 276 |

The slowest step is the tier's start-up, `import pln` in the embedded python: about 150 of 276 ms. Of that, numpy
alone is 128 ms (`python -X importtime`: pln 161 ms total). Next come the py_call round trips that ship the
statements, about 95 ms, of which the tier's own work is 45 ms. The asks are about 22 ms. Fixes not done here: make
numpy lazy (it is used only in owners.py, for the Gauss-Jacobi nodes of Beta owners; import it inside that function), or keep one tier
process per router session; and ship each round's statements in one py_call.

## 5. Open
- A DECLINE has no chainer answer on ChainerGame programs: the CeTTa chainer image returns () (section 2). The
  fallback is wired and counted, but it only helps once the chainer answers these keys.
- cettapack push is refused (the deploy key is read-only). The branch hive/t-2026-12-06-cettapack-jsg-integrate is
  local in work/integ-wt.
- The janus env is host-local: tmp/integ/janus_t/pylib (libpython3.13 symlink) and toolchain/masterenv (python3.13,
  janus-swi, numpy 2.2.6).

## 6. Commits (branch hive/t-2026-12-06-cettapack-jsg-integrate on f3c3c26, worktree work/integ-wt, local)
8c52557 Do 1 observe_items | d1a7df5 e2e harness | 48ae7e6 router JSG=1 + grid + profile | d6767dd items_bench, cmp_acc.sh | this report.
