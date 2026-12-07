# CeTTa supercompilation Phase 2D: cold path as one run, side-effect-aware routing, cheaper replay

Hive task t-2026-12-06-cettapack-sc-p2d-cold-side-effects. Started from cettapack main 1a50f24 (P2C merged).
Branch hive/t-2026-12-06-cettapack-sc-p2d-cold-side-effects. Evidence: evidence/p2d-2026-12-07/ (README.md, RESULT.md).
No CeTTa source is patched in this phase; every run uses P2C's cetta-sc1 binary (sha256 40a16c29db2c14b5).

## Flags

CETTAPACK_P2D (default on whenever CETTAPACK_P2C is on) gates every change to gen_lazy.py and mk_replay.py. With
CETTAPACK_P2D=0 their output is byte-identical to main 1a50f24 (bench/sc-cov/p2d_gen_identity.sh). The P2D router is a new
script, bench/sc1/accept/accept_p2d.sh; accept.sh, summ.py, pln_lazy.metta and pln_capq.metta are unchanged.

## 1. Cold path as one run (accept_p2d.sh, p2d_coldgate.py)

On a key MISS the router does, in order:

1. Key and export in one process: `t_cc cc` computes the full key and, on a miss, exports dag/map with the in-process C
   exporter into the cache entry. The Python export (sigcache.py + export_kb3.py) is gone from the key-miss path. The C
   export is byte-equal to export_kb3.py (P2C: 96 of 96; here the router compares both after every cold run, outside the
   timed path: EXPORTCMP lines). With one component-id memo for all programs (P2D_MEMO; a live router has one cache) the
   cetta binary and the chainer image are hashed once, not once per program.
2. proof_proto2.py and gen_lazy.py on that dag/map.
3. The capture program runs in place of the plain program.
4. mk_replay.py builds the replay file and the expanded capture stdout (every tagged line replaced by what the plain
   program prints) from that same run.
5. The cold gate decides what is printed (p2d_coldgate.py). How a difference is detected at run time:
   - P2D_COLD_VERIFY=par (the default, and the mode of every run in the evidence): the plain program is started
     concurrently with step 1 and runs while steps 1 to 4 run. The gate compares the expanded capture stdout with the plain
     stdout byte for byte, and the two exit statuses. Only if they are identical is the expanded capture stdout printed as
     the program's output. On any difference the plain stdout is printed instead, a COLDGATE line logs the first
     differing line, and the file gets a keep marker, so its replay is never used. The wall time of the cold run is
     the longer of the two runs plus the offline steps, but CPU time is two runs.
   - Structural checks run in both modes and also send the plain output to the user: capture exit status non-zero,
     mk_replay.py refusing the capture (a missing, out-of-order or malformed (cap J ...) line, or a malformed capq/capqc/
     capw line), or the program text using one of the tag heads (cap, capq, capqc, capw, capw-end).
   - P2D_COLD_VERIFY=struct: no plain run unless a structural check fails; then the plain program runs (a second run)
     and its output is printed. This mode makes the cold path one chainer run in CPU too, but a difference that leaves
     the capture structurally intact would not be seen before printing. It is not the default.
6. `t_cc put` stores the replay sha in the cache entry.

The warm rounds are P2C's (same arms, gate, key check, keep rule). The cost rule is P2C's: the file stays on the chainer
if the round-1 replay plus key check is not faster than the capture. Because the capture now runs next to the plain
program, the capture time used is capped by the round-1 plain time (min of the two), so the concurrency can only make
the rule stricter.

## 2. Side effects (gen_lazy.py, mk_replay.py, p2d_state.py)

P2C's four failing files had two different causes.

(a) Deferred compileadds. The replay defers compileadds and ingests them only when a query falls back to the chainer. A
statement that reads or writes chainer state outside a routed query (query-materialize, cached-base-rate, set-base-rate,
a match on &kb, a forward-chain before a query) then ran against an empty or stale chainer KB when the earlier queries had
been answered natively (query_materialize, forward_backward_compose). Fix: p2d_state.touches_state() decides from the
chainer image's own definitions whether a directive (with its routed queries removed) can touch chainer state: a &space
token, a state primitive (match, get-atoms, add-atom, get-state, callPredicate, ...), or a function whose definition
touches state, transitively over the call graph of the image and the program. Such a directive first ingests every
deferred compileadd before it (pln-ingest-upto), so it sees the chainer KB the plain program would have at that point.

(b) Writer queries. A chainer query can leave state that a later query or statement reads; in these files it is the
base-rate cache (harvest-base-rates at the end of every chainer run). Detection is by analysis of the capture run:
- p2d_state.state_model() derives the chainer's cross-query state from the image sources: every &space the chainer
  names (except &self) plus the KB index spaces, and every change-state!/next-search-id counter, minus the per-query
  scratch state that chainer-run-many clears or resets at the start of every chainer run (its explicit
  remove-all-atoms list, the bwd_gid/bwd_pid/bwd_live_epoch reset, and bwd_root_count, which it assigns before reading).
- The capture wraps every routed query: pln-wsnap records, for each space, SWI-Prolog's variant_sha1 of its atom list
  (variable names do not matter) and each counter's value; the query runs; pln-capw prints (capw RQ space NAME -
  CONTENT-AFTER) for every space whose digest changed, (capw RQ counter NAME BEFORE AFTER) for every changed counter,
  then (capw-end RQ). These lines are not program output; mk_replay.py removes them from the expanded capture. (A first
  version kept full copies of the spaces across the query; on s0_w3_benchgen, whose &kb holds 3957 facts, that made the
  capture take 96 s instead of 58 s.)
- mk_replay.py: a query is a writer if it changed a space (any digest change, including a re-store in another order) or
  a counter that is not an id counter, and something runs after it. Id counters (next-search-id keys, ctxid, particleid) only name fresh objects; whether a skipped increment
  shows in the output is left to the whole-file gate.
- A writer whose native answer passes P2C's closed/open-query check is served natively and its effect is replayed
  (pln-qi-eff): each changed space is set to the content the capture recorded after that query, at the point where the
  plain program had the change, i.e. after the G deferred compileadd groups that precede the query and before group G.
  If those groups are already ingested the effect is applied at once; otherwise it is registered and pln-ingest-upto
  applies it just before it ingests group G (or at its end), so every chainer query and every state-touching directive
  after it sees the effect in plain-program order. A program that never ingests again never observes the effect. (A
  first version ingested every earlier compileadd before the native answer; on s0_w3_benchgen that ran 3957 compileadds
  in every replay.) This is allowed only if the query ran exactly once on the capture, changed only spaces, and the recorded
  content is at most 256 KB; otherwise the writer stays on the chainer (pln-qi-full-fallback).
- Every decision is logged per query in PREFIX.writeq.log (and in closedq.log/openq.log for the routed decision).

No later query is removed or skipped: every query directive of the program is in the replay file, either answered
natively (after the capture showed the native answers equal the chainer's) or by the chainer. The whole-file gate still
compares the replay's stdout with the plain program's in every round.

forward_incremental_base_rates fails its own assertion on the chainer (plain exit status 1); it is left out of the count.

## 3. Cheaper replay and key (item 3)

Profile (scratch/p2d/prof1-3.log, explicit_exists, 3 runs each): process start plus the chainer import is 62-69 ms and
is the floor of every run, routed or not; the replay header (proof facts, wrappers) adds 5 ms; the kernel load adds about
0 ms; the key check on a HIT is 1-2 ms. The cost in the kept files was the lazy ingest: one import! of a deferred-group
file costs about 28 ms, so explicit_exists' 9 groups took 540 ms against 300 ms for the same compileadds run in place.
Change: the deferred compileadds' definitions (= (pln-deferred G J) (compileadd ...)), the same text as P2C's group
files, are placed in the routed file itself and pln-ingest-group runs them without import! (inline definitions load in
about 3 ms for 27 compileadds). Above 200 deferred compileadds (P2D_INLINE_MAX) the file keeps P2C's import path, because
many definitions load slowly (s0_w3_benchgen has 3957). A first version stored the compileadds as data atoms; it was
dropped after the 1a run: a compileadd argument that calls a function (stationops_fold_inverse's (station-candidates)) is
evaluated in a definition body but not in a data atom, so that file's replay failed the gate in round 1 (it was kept on
the chainer, no wrong answer was served), and 3957 data atoms made s0_w3_benchgen's replay take 28 s. On a key MISS the
key now costs 1-2 ms with the shared id memo, against 160-175 ms in P2C (each program hashed the 32 MB cetta binary and
the chainer image again).

## 4. Slowest remaining step

The capture run: 67.1 s of the 72.1 s cold wall time on the 40 suite files (evidence/p2d-2026-12-07/e2e/e2e_final.cold.md).
It is the program's own chainer run plus the write snapshots and the closed-query check, and the default mode pays a
second, concurrent chainer run as the plain-output check. Replacements: (1) P2D_COLD_VERIFY=struct, implemented and
measured (73.9 s wall, one chainer run of CPU, printed output equal to plain on 40 of 40), not the default because it
cannot see a well-formed capture that differs from plain before printing; (2) proposed, not implemented: for an edit that
P2B's fast-edit check calls covered, rebuild the replay from the previous version's capture without a chainer run.

## Results

See evidence/p2d-2026-12-07/RESULT.md: cold wall 72.1 s against P2C's 132.7 s; 57 of 91 kernel-exact ids served (P2C 50);
1a RUNS=3 39/39 PASS at 3.11x; suite e2e 1.95x on all 40 files (P2C 1.81x); flags-off identity; fe/adv/joint pass.
