# cettapack joint tier S5 fixes: sound case index, facts indexed on arrival

Supersedes: t-2026-12-06-cettapack-jsg-s5-s6

## Summary

The order asked for three things: make the joint kernel's per-case index sound when a caller edits its fact list in place, index facts when they arrive instead of on the first query, and give the w20 decline time including the Python hand-off. All three are done and no answer changed. On the reviewer's kind of probe, 1,000 random models with one fact line replaced in place, the S5+S6 code gives a stale answer in 415 models and the fixed code in none, both through `ask(list)` and through the new `observe` + `ask(None)`. The 56 suite runs give byte-identical beliefs. 1,000 random edit sequences still equal a full replan, and so do 1,000 more each with the list edited in place and through `observe`.

Speed, lures l (1,201 fact lines per case), µs per query, median of 20 rounds: a cold query falls from 3,611 to 242 through the adapter's new path. The index build and the zero-mass checks for components with no query now run in `observe` when the facts arrive (about 3.4–3.7 ms per case, off the query path). A warm query costs 41–45 before, depending on how the list is handed in. After, it costs 31 through the adapter's path and 30–43 through `ask(list)`. The sound check itself costs 1.4 µs per ask on the same strings and 10 µs on re-rendered ones. The w20 grid is declined in 0.70 ms of planner time, 1.57 ms with the Python hand-off. One finding against my own S5 proposal: the compiled block regex is no faster than `str.split`. Filing each line in Python costs about 1.7 ms per case and is now the slowest step. My proposed replacement is to hand `observe` the suite's structured evidence instead of text. Nothing is waiting on a decision.

## Branch and commits

Branch hive/t-2026-12-06-cettapack-jsg-s5-fixes, from f5452ae (S5+S6). Main (041443c) merged cleanly in f1c7b85. Then:
- c3946a4: sound case index in pln.py, `Kernel.observe` and `ask(None, ...)`, block-regex tokenizer; tests/test_s5f.py (in-place probe, observe, tokenizer equivalence);
- 571b505: the adapter (jsg_backend.py) observes each period's facts, then asks `ask(None)`; bench_s5f.py;
- 180e3cf: s56_check.py edit sequences in copy / in-place / observe modes;
- d7851dc: `observe` also settles the zero-mass verdicts (`_settle`);
- after that: this report, s5f_steps.py, and the logs in out/s5f/.

Changed paths are only under kernel/joint/. Not pushed (the deploy key is read-only); the branch is local in /hive/protomega2/work/cettapack, worktree /hive/protomega2/work/s5f-wt.

## 1. Sound case index (review finding 1)

`_case_index` no longer reuses an index because the list is the same object with the same length and last element. The kernel keeps its own copy of the indexed lines (`ix.text`). An ask reuses the index only when the list equals that copy, or when the copy is an exact prefix of the list, in which case only the new lines are added. Anything else rebuilds: an in-place replacement, a removal, a reorder. The compare is Python list equality. Equal strings that are the same objects compare by pointer, so an unchanged list costs one pass. (out/s5f/steps.log, lures l largest case, 1,201 lines: 1.4 µs with the same strings, 9.7 µs with re-rendered equal strings. Told block of 25,300 lines: 27 / 209 µs.)

The probe (tests/test_s5f.py `inplace_probe`) does what the review describes. It asks, then replaces one hard fact line in place with `facts[i] = ...`, flipping its value. Half the time it also reassigns the last line to its own text. Then it asks again with the same list object on the same kernel and compares with a fresh kernel. Every model in the probe has a line to flip.

| code | models | models with a stale answer, `ask(list)` | same, `observe` + `ask(None)` |
|---|---|---|---|
| S5+S6 (f5452ae) | 1,000 | **415** | (no observe) |
| this branch | 1,000 | **0** | **0** |

(out/s5f/inplace_probe.log. The unit tests run 200 models per path. The S5+S6 code is stale in 93 of those 200; the review's own probe counted 107 stale answers among 168 applicable models.) Further tests: an equal copy of the list is a hit; a reverse or a removal rebuilds; `ask(None)` on an unobserved case raises; `observe` survives a later tell.

Edit sequences (s56_check.py edits): 1,000 sequences with a new list per edit, worst |inc - full| = 0, PASS (out/s5f/edits.log). Then 3,000: 1,000 per mode (new list / one list edited in place / `observe` + `ask(None)`), 89,210 answers, worst 0, 0 fails, PASS (out/s5f/edits_modes.log, run again after d7851dc with the same output).

## 2. Facts indexed on arrival

`Kernel.observe(case, lines)` builds the case's component index when the facts arrive, or adds to it. It also settles the zero-mass verdicts of all the case's components (`_settle`, the code that was inline in `ask`, now shared). A verdict depends only on the component's hard evidence and is memoized by that evidence, so settling it early changes no answer. `ask(None, queries, case)` then answers from the kernel's copy, with no reuse test on the query path. `ask(list, ...)` still works as before, now with the sound test.

The adapter (`JointKernel.beliefs`) calls `observe(period, facts)`, then `ask(None, atoms, case=period)`. The suite calls beliefs once per period. If it called it twice for the same period, the second observe would compare the lines with its copy, so a changed observation is never answered from the old index.

Tokenizing: the flat form `(: id (pred arg case) (STV s c))` is matched by one compiled regex (`_FLAT_LINE`) over the joined block. A line it does not match, or a block whose lines contain a newline, takes the old per-line split path. tests/test_s5f.py checks that both paths build the same index on 80 random models, including irregular spacing, nested arguments, empty lines, embedded newlines and repeated report ids.

56 suite runs: `beliefs_dump.py` of this branch against the committed S3 reference out/beliefs_s3, no differences. Checked twice: after the adapter change and after `_settle` (out/s5f/beliefs_diff.log). 41 unit tests OK (out/s5f/unittest.log).

## 3. w20 decline time (review finding 2)

out/s5f/grid.log (s56_check.py grid, median of 21, load1 6.8):

| grid | route | planner alone (C thread CPU) | with the Python hand-off (model dict + ctypes arrays + planner) |
|---|---|---|---|
| w10 | admit | 0.13 ms | 0.40 ms |
| w12 | admit | 0.27 ms | 0.64 ms |
| **w20** | **budget-table** | **0.70 ms** | **1.57 ms** |
| w30 | budget-table | 1.95 ms | 3.87 ms |

So "under 1 ms" holds for the planner decision only. With the hand-off, the w20 decline takes 1.6 ms.

## Lures: cold and warm, before and after

bench_s5f.py records the suite's 20 rounds of lures (seed 1) and replays each round on a fresh kernel, timing thread CPU per query. It measures every way a caller can hand the facts in, not only the same list object:

- **cold**: the first `ask(list)`;
- **warm same**: a second ask with the same list object;
- **warm copy**: `list(facts)`, a new list of the same strings;
- **warm new**: a new list of new, equal strings, like a caller that re-renders its facts each time;
- with observe: **observe** (arrival), then **cold** and **warm** `ask(None)`.

µs per query, median over the rounds. Before is f5452ae, run twice. After is this branch, the lures l row run twice. Load1 was 6.5 to 7.7 throughout (out/s5f/bench_before.log, bench_after.log).

| lures | code | cold | warm same | warm copy | warm new | observe (arrival) | cold `ask(None)` | warm `ask(None)` |
|---|---|---|---|---|---|---|---|---|
| l (1,201 lines) | before | 3,546 / 3,611 | 41.1 / 40.9 | 40.7 / 40.4 | 44.3 / 45.1 | - | - | - |
| l | after | 3,563 / 3,626 | 43.0 / 42.6 | 34.7 / 30.3 | 37.9 / 38.1 | 3,389 / 3,496 | **242 / 255** | **30.9 / 31.3** |
| m (121 lines) | before | 754 / 738 | 31.9 / 31.7 | 25.5 / 25.5 | 23.8 / 23.4 | - | - | - |
| m | after | 777 | 33.2 | 24.3 | 22.7 | 627 | **203** | **29.1** |

**Warm cost of the sound check.** On the same-list path, warm goes from about 41 to about 43 µs: +1.5 to 2 µs per query, matching the 1.4 µs compare. On lures m it goes from 31.8 to 33.2. A copied list or re-rendered strings are not slower than before. Before, they already went through the append path's prefix compare, and the new code compares once instead of slicing first. The "warm same" ask is the first repeat on the kernel. It runs 6–9 µs above the copy measured right after it: lures m before and after, lures l after. Lures l before is the exception, because there the copy also paid the append path's slice and compare. Through the adapter's path (`ask(None)`) there is no compare at all: 31 µs.

**Cold.** `ask(list)` cold is unchanged, since the build still happens inside the ask. The adapter's path moves it out: 3.6 ms → 0.24 ms per query on lures l, and 0.75 → 0.20 ms on lures m. The arrival cost is about the same total (3.4–3.7 ms per lures l case), now paid once per period in `observe`.

## Slowest remaining step and its replacement

out/s5f/steps.log (s5f_steps.py, lures l, per case): `observe` index build 2.7 ms, zero-mass verdicts 1.0 ms; cold `ask(None)` 242 µs per query (plan 84, ground 53, prune_key 47, eval 25, parse 9).

The slowest step is still the per-case index build, now at arrival. My S5 report blamed it on `str.split`. That was wrong. Over the block, the compiled regex alone takes 333 µs against 197 µs for a per-line split. The whole `_index_add` takes 1.71–1.78 ms with the regex and 1.67–1.76 ms with split, alternating runs. So the regex is kept as the order asked, but it is not a speed-up. The time goes into filing each of the 1,201 lines in Python: the report-id check, the component lookup, list appends and float parses, about 1.4 µs a line.

**Proposed replacement:** stop rendering the evidence to text and parsing it back. The suite's observation already holds structured evidence ({(var, case): value}). The adapter would hand that to a `Kernel.observe_items(case, items)` that files whole groups at once: one dict lookup per template variable, hard values straight from the ints. The S2 path would get the lines only for the query's components, rendered on demand. Expected: well under 0.5 ms per case, and the same answers, checked by the same byte-identical dump. If text must stay the interface, the alternative is to move `_index_add` into C (jsg.c).

## Reproduce

    cd kernel/joint && make && (cd ../joint_bounds && make)
    python3 -m unittest discover -s tests -t .                # 41 tests
    python3 s56_check.py edits 1000; python3 s56_check.py edits 3000 copy,inplace,observe
    python3 s56_check.py grid
    CGB_SRC=<ChainerGame 75f1ca9>/src python3 beliefs_dump.py . OUT && diff -r out/beliefs_s3 OUT
    CGB_SRC=... python3 bench_s5f.py lures:l lures:m          # before: copy bench_s5f.py into an f5452ae kernel/joint and run it there
    CGB_SRC=... python3 s5f_steps.py lures:l

Run Python without the conda toolchain on PATH. make needs the toolchain's gcc. No note-derived content: the changes are code, synthetic random models, and logs of the suite's synthetic runs.
