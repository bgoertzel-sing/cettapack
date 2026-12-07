## Summary
Asked: put the joint tier into the 1a router (opt-in, with DECLINE fallback and route tags), pass evidence as structured items, and time ChainerGame end to end through CeTTa against master 33cca343. This revision answers review 1 (6 findings).

Answer: all three are done and committed on hive/t-2026-12-06-cettapack-jsg-integrate (local; the deploy key is read-only). With JSG=1, the router (bench/sc1/accept/accept.sh) runs a recorded ChainerGame program in CeTTa, with the joint tier in the same process through janus. Every answer is printed with its route tag. Other files are declined, and so are routed runs that fail (rc != 0, no tier-stats, or an empty round). Both fall back, tagged, to the unchanged 1a path. With the flag off, the 13-file acceptance (RUNS=3) gives 210/210 outputs byte-identical to v3.2, with the same router decisions; the check now runs against committed sha256 references. w4 passes its gate 3/3. The review grid covers explaining-away s/m/l, treewidth w3/w10, lures m/l and unknown-dependence s/m/l, at seeds 1 and 2, end to end. All 20 runs reach coverage 1.0 with every key answered: jsg-route learned error is at most 7.4e-16, and unknown-dependence gives sound intervals on the bounded route. Routed runs are 2.8x to 71x faster than master's timed suite and 48x to 267x faster than the master process. Unknown-dependence was broken in round 1 and now works.

Open: the rule-by-rule (CeTTa chainer) column stays empty. At the b0e24f9b pin, PeTTaChainer has no inversion through an Or child, so every ChainerGame key returns (). Probes in kernel/joint/e2e/rbr_probe show this. A declined key therefore falls back correctly but gets no answer. Adding Or-child inversion to PeTTaChainer is a separate task. Smaller follow-up: make numpy a lazy import in the tier, since start-up is the slowest step.

Supersedes: t-2026-12-06-cettapack-jsg-s5-fixes

## Review 1 response (review-1 by reviewer.claude, 22:05; commits 11abfba, d500b85 and one more for this report)

**F1: unknown-dependence rules were filed as facts.** Fixed in 11abfba. route_prog.py now classifies a statement by its shape (`is_rule`: `(: name (Implication A C) tv)`, ground or templated) rather than by whether it contains `$`. The 40 ground per-case rules of unknown-dependence therefore reach `jsg-rules`, and `parse_fact` never sees a CTV. The bounded answers also carry their sound interval through CeTTa (answers.py, jsg_tier.py). Rerun: all 6 unknown-dependence runs (s/m/l, seeds 1 and 2, 3 reps) answer 20/20 on the bounded route with rc 0/0/0 (F3 table).

**F2: there was no fallback when a routed run failed.** Fixed in 11abfba (bench/sc1/accept/accept.sh). In each JSG round the script checks for three failures: rc != 0, a missing `(tier-stats ...)` line, or an empty round `()`. On any of these it stops the JSG rounds, logs `ROUTE <n> jsg-fail rc=<rc> why=<last stderr line> -> 1a path`, and runs the file on the normal 1a path. Canary (r2/f2fb: JSG=1, RUNS=1, cg_ea_s_s1, with JPYLIB set to a nonexistent path so the janus py_call fails):
`cg_ea_s_s1 jsg r1 rc=2` -> `ROUTE cg_ea_s_s1 jsg-fail rc=2 why=error: uncaught PeTTa error: (Error (existence_error procedure (: janus (/ py_ca... -> 1a path`, after which the 1a capture runs. One limit: the 1a path answers nothing on ChainerGame keys anyway (see F4), so for these programs the fallback is correct but adds no answers.

**F3: Acceptance 2 scope.** Done. kernel/joint/e2e/grid_e2e.sh ran each game at seeds 1 and 2, every run end to end through CeTTa (record, route, replay, scored by the suite), with 3 reps against native master 33cca343. Per-run JSON is in out/integ/r2/ and the table in evidence/integ-review1/grid_table.md. All 20 runs have coverage 1.0, rc 0/0/0, and every key answered:

| game | keys | route | learned_error routed / master | routed warm ms | x vs master suite | x vs master process |
|---|---|---|---|---|---|---|
| explaining-away s / m / l (s1) | 22 / 29 / 42 | jsg | <=7.4e-16 / 5.8e-17, 4.5e-02, 9.3e-02 | 376 / 229 / 216 | 8.6 / 54 / 65 | 93 / 231 / 199 |
| treewidth w3 / w10 (s1) | 60 / 200 | jsg | 5.0e-17, 4.0e-16 / 0.22, 0.10 | 245 / 1714 | 71 / 51 | 171 / 93 |
| lures m / l (s1) | 22 / 22 | jsg | 6.6e-17 / 5.8e-17, 5.4e-02 | 317 / 940 | 21 / 41 | 98 / 65 |
| unknown-dependence s / m / l (s1) | 20 each | bounded | (interval answers) | 187 / 133 / 289 | 4.4 / 6.8 / 3.2 | 267 / 211 / 86 |

Seed 2 is in the same range: x vs the master suite spans 2.8 to 71 across all 20 runs. The lures answers are byte-identical to the base game's (lure invariance). The routed learned error is float noise. The master's error grows with size: master answers are approximate, and the joint tier is exact.

**F4: rule-by-rule column / the CeTTa chainer returning ().** Diagnosed with kernel/joint/e2e/rbr_probe/ (run.sh diffs each probe against an .expected file on the b0e24f9b image; all reproduce). Results at the pin:
- CTV rules work forward. ctv1 and fwd_t give the same answer as the STV form (stv1).
- Inversion works only with ground history facts for the cause (inv_t2 answers, with c=0.0017 from h1..h4). A bare inversion query with no cause history returns (), both templated (inv_t) and ground (inv_g).
- Inversion through an Or child returns () at every size tried (inv_or2..inv_or5). ChainerGame queries ask for a Cause given an Effect that is an Or of Hits/Leaks, so every ChainerGame key ends in (). This is a missing rule (Or-child inversion) in PeTTaChainer at the pin, not a CTV parse problem.

So no honest rule-by-rule column exists to report: its answers would all be (). The column needs Or-child inversion in PeTTaChainer first, which is outside this task.

**F5: w4 in the flag-off acceptance, and making the v3.2 byte check reproducible.**
- w4: bench/sc1/accept/w4_gate.sh ran with JSG unset (RUNS=3; log in evidence/integ-review1/w4_gate_flagoff_log.txt). The capture returned rc 0 (1243 s), and the expanded capture matches the S1 chainer reference sha 08d2acb4. All three replay rounds have rc 0, sig HIT, stdout_vs_ref=EQ and GATE=PASS (5.3 / 4.0 / 3.3 s). The flag-off router is unchanged on w4.
- The v3.2 reference no longer needs tmp/scp1/v32/acc. evidence/integ-review1/v32_acc_out.sha256 holds the sha256 of each v3.2 acceptance output, and v32_acc_decisions.txt holds its 44 GATE/KEEP lines. kernel/joint/e2e/cmp_acc_sha.sh NEW_OUT checks a new run against them. On the flag-off run (13 workloads, RUNS=3) it reports `outputs identical=210 differ=0 missing=0; GATE/KEEP decisions SAME`, the same as cmp_acc.sh against the directory.

**F6 (minor).** Written up in kernel/joint/e2e/README.md:
- Prerequisites: `cd kernel/joint && make && (cd ../joint_bounds && make)`. tests/test_s56.py and the unknown-dependence e2e need joint_bounds, and tests/test_jsg.py needs build/libjsg.so.
- Case boundaries come from the generator's `;@resolve` comments. Chainer-driven discovery would need the chainer to report each fact's ground case key (e.g. the h1..hN argument), or a declared case-key position per predicate. Neither exists today.
- The tier renders the Prolog terms to text (jsg_tier.render) and re-parses them: one render and one parse per told atom. The whole tier takes 14-560 ms in the grid (tier ms column), so this step is not the critical path at these sizes. A term-level bridge would remove it.
- Also fixed: table.py no longer crashes on games without a learned error (unknown-dependence).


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
- A DECLINE or jsg-fail has no chainer answer on ChainerGame programs: PeTTaChainer at b0e24f9b lacks Or-child inversion (Review 1 response, F4). The
  fallback is wired and counted, but it only helps once the chainer answers these keys.
- cettapack push is refused (the deploy key is read-only). The branch hive/t-2026-12-06-cettapack-jsg-integrate is
  local in work/integ-wt.
- The janus env is host-local: tmp/integ/janus_t/pylib (libpython3.13 symlink) and toolchain/masterenv (python3.13,
  janus-swi, numpy 2.2.6).

## 6. Commits (branch hive/t-2026-12-06-cettapack-jsg-integrate on f3c3c26, worktree work/integ-wt, local)
8c52557 Do 1 observe_items | d1a7df5 e2e harness | 48ae7e6 router JSG=1 + grid + profile | d6767dd items_bench, cmp_acc.sh | cdc9a3f, be6822d report | review 1: 11abfba F1/F2, d500b85 F3-F6 evidence, then table.py fix + evidence logs + this revision.
