# P2E evidence (t-2026-12-07-cettapack-sc-p2e-verify-cost)

Branch hive/t-2026-12-07-cettapack-sc-p2e-verify-cost, started from hive/t-2026-12-06-cettapack-sc-p2d-cold-side-effects
(72953b4; P2D's PR had not merged, origin/main is 3a2ffc1). Host pop-os, nproc 8. Every timed run serialised with
flock /tmp/cettapack-bench.lock. CeTTa: P2C's cetta-sc1 (sha256 40a16c29db2c14b5; P2E patches no CeTTa source); t_cc
sha256 1e3e0fea (P2D's). Images: scratch/p2e/img (copy of P2D's img_acc) for the suite, make_image.sh into
scratch/p2e/img_acc for the 1a programs. Design: docs/p2e-verify-cost.md.

## Code versions used by each run
- 27f5950 (cost rule v2, the final rule): the three suite repeats (e2e/rep1..3) and the 1a run (acc/). The 1a run and
  repeat 3's counter started at 653f0d4/27f5950; between them only bench/sc-cov/p2e_served.py changed (not used by any
  timed run).
- ff781c1 / 3e94cb9 (cost rule v1; same cold path as v2): the P2D-mode and next-mode cold runs (cold/) and the v1 repeats
  (e2e/v1/). The cost rule does not touch the cold path, so the cold tables stand for v2.
- b625f7b: forced-mismatch tests (mismatch/mm1, mm2); ff781c1: next-mode forced mismatch (mismatch/pilot_next_mm).

## Commands (scripts/)
- scripts/final_chain.sh (v2), run as flock /tmp/cettapack-bench.lock sh final_chain.sh: served_run.sh for 3 independent
  repeats (fresh cache each: rm -rf of the output dir, new key, cold path, probation, RUNS=3 rounds, 40 suite stems), then
  acc_chain.sh (1a: make_image, accept_p2e.sh RUNS=3 on 13 programs, summ_p2e, fb_gate, run_tveq, proof_check), genid_run.sh
  (flags-off identity against main 3a2ffc1), joint_bounds and joint unit tests. Log: scripts/final_chain.log.
- scripts/final_chain_v1.log: the v1 chain (repeat 1, P2D-mode cold, next-mode cold, repeat 2, stopped during repeat 3).
- served_run.sh = e2e_run.sh (accept_p2e.sh per stem) + summ_p2e.py + p2e_served.py + p2d_served.py (P2D's counter on the
  same run) + p2c_e2e_table.py.
- cold/: P2E_COLD_ONLY=1 P2E_COLD_VERIFY=par (P2D's cold path) and =next, 40 stems. Tables by bench/sc-cov/p2e_cold_table.py.
- mismatch/: P2E_FORCE_MISMATCH="e2e_direct e2e_smokes e2e_base_rate_cache" RUNS=2 on direct, smokes, base_rate_cache and
  query_adds (control); P2E_VERIFY_DELAY_S=5 with direct forced and query_adds; next mode with query_adds forced.
  mm_keycheck.txt: a lookup of each forced program in a copy of its cache, ignoring the keep marker.
- e2e/stability.md: bench/sc-cov/p2e_stability.py on the three v2 repeats; e2e/v1/stability_v1.md on the two v1 repeats.
- e2e/noise.txt: the measured noise of one paired sample (H).
- served (final counter): e2e/rep3.served_final.{out,tsv}: p2e_served.py at the branch head, rerun on repeat 3 after the
  chain (its replay files are the ones on disk). Repeats 1 and 2 were counted by the version before the pln-qraw
  statement fix; that fix only changes the reason text of 2 ids that are never served (math#7, test#37).

## Sanity gate (docs/EXPERIMENT_SANITY_GATE.md)
- Known-answer canary through the production path: the plain arm of every run; every cold answer checked against a real
  plain run (VERIFY, in the background); round-1..3 GATE lines (replay vs plain, printed cold output vs plain); each
  probation pair gated (replay output == plain output); forced-fallback gate on the 1a programs.
- Per-unit structural check that refuses bad results: p2d_coldgate.py, mk_replay, p2e_verify.py (drop + keep on DIFF), the
  harness refusing a HIT whose verify state is not EQ (VIOLATION; none), p2e_served's diagnostic run equal to plain.
- Pilots before long runs: pilot1, pilot_bg, pilot_next, the forced-mismatch tests, then the chains.
- Ledger: this file, final_chain logs, hive progress reports.
- No note-derived content: code, scripts, public PeTTaChainer fixture outputs, timings, ids and counts.
