# P2D evidence (t-2026-12-06-cettapack-sc-p2d-cold-side-effects)

Started from cettapack main 1a50f24 (P2C merged). Final runs at branch head ea84135 (code); this evidence and the doc are
committed after it. Host pop-os, nproc 8. Every timed run was serialised with flock /tmp/cettapack-bench.lock.
CeTTa: P2C's cetta-sc1-final (sha256 40a16c29db2c14b5), copied to scratch/p2d/cetta-p2c-final; P2D patches no CeTTa
source. t_cc built from this branch's bench/sc1/cpx (sha256 1e3e0fea..., identical to P2C's t_cc_p2c). Images: make_image.sh
(PeTTaChainer b0e24f9b, PeTTa e038e4db) into scratch/p2d/img and scratch/p2d/img_acc.

## Commands (scripts/)
- scripts/final_chain.sh, run as flock /tmp/cettapack-bench.lock sh final_chain.sh (log scripts/final_chain.log):
  - acc/: CETTA=cetta-p2c-final TAG=acc TCC=t_cc sh acc_chain.sh = make_image + accept_p2d.sh RUNS=3 on the 13 1a programs
    (P2D_COLD_VERIFY=par, shared id memo), summ_p2d.py, fb_gate.sh, run_tveq.sh, proof_check.py. All rc 0 (acc/acc_chain.log).
  - e2e/: IMG=img_acc sh served_run.sh e2e_final 3 = e2e_run.sh (accept_p2d.sh per suite stem, RUNS=3, 40 stems), summ_p2d.py,
    p2d_served.py, p2c_e2e_table.py. p2d_served.py was rerun after the chain with a fix to its pln-qi-eff argument parsing
    (the first count, 46, misread the effect-replayed queries; e2e_final.log has it); e2e_final.served.out is the rerun (57).
  - fe/: fe_run.sh, adv_run.sh (P2C's scripts with this branch's paths); fe_cmp.txt = scratch/p2c/fe_cmp.py against P2C's verdicts.
  - tests/: make + python3 -m unittest in kernel/joint and kernel/joint_bounds. joint_unittest.log errored 2 (libjb.so not
    yet built in this fresh worktree when joint ran first); joint_unittest2.log is the rerun after joint_bounds was built: 41 OK.
- e2e/e2e_final.cold.md: python3 bench/sc-cov/p2d_cold_table.py evidence/p2c-2026-12-06/e2e/accept_log.txt e2e/accept_log.txt
- struct/: P2D_COLD_VERIFY=struct, 40 stems RUNS=1 (scripts/struct_run.sh), cold table as above.
- identity/: scripts/genid_run.sh = bench/sc-cov/p2d_gen_identity.sh, main 1a50f24 (git archive) against this tree with
  CETTAPACK_P2D=0; mk_replay on P2C's final captures. Run at ea84135 (dirty=2: p2d_served.py and the doc, neither used).
- prof/: scripts/prof.sh variants (item 3 profile): prof1 explicit_exists arms; prof2/prof3 ingest mechanisms; prof_w3 and
  prof_w3cap the s0_w3_benchgen snapshot and capture timings.
- pilots/: pilot5 (cd61bcc, RUNS=1, 40 files; superseded design, data-atom ingest) for reference only.

## Results (see RESULT.md)
- Cold wall on the 40 suite files: P2D 72.1 s (measured) against P2C 132.7 s (plain run + cold steps); key/export 0.25 s
  against 11.2 s; capture 67.1 s against 59.8 s. Struct mode: 73.9 s and one chainer run of CPU.
- Item 1 gate: 39 of 39 COLDGATE struct=OK plain=EQ printed=capture, all equal to the round-1 plain run;
  forward_incremental_base_rates printed the plain output (its capture exits 1 like the plain program). 1a: 13 of 13.
- Served natively: 57 of 91 kernel-exact ids (P5 12/12, P5+P7 1/1, P7 4/6, P9 3/8, base 37/64); 0 outside the exact set.
- 1a: RUNS=3, 39/39 gates PASS, FB 11/11 (+2 NA), TVEQ 14/14, proof 19/19, 3.11x, no routed workload under 1.00x.
- e2e: 33 routed files 2.29x; all 40 files 1.95x (P2C 1.81x).
- Flags off: suite 56 SAME + 2 same-failure, 1a 13 SAME. fe equal to P2C outside check_ms; adv 14/14; joint 41 OK; joint_bounds 9 OK.

## Sanity gate (docs/EXPERIMENT_SANITY_GATE.md)
- Known-answer canary through the production path: every run's plain arm; each cold run's printed output is checked
  against the concurrent plain run (COLDGATE) and again against round 1's plain run (GATE cold_printed_vs_plain), and every
  round's replay output against plain (GATE replay_vs_plain); forced-fallback gate on the 1a programs.
- Per-unit structural check that refuses bad results: p2d_coldgate.py (capture rc, mk_replay acceptance, tag heads),
  mk_replay's assertions, the whole-file gate and keep markers, p2d_served's diagnostic run equal to plain.
- Pilots before long runs: pilot1-7 (scratch/p2d), one stopped final chain (data-atom ingest; see RESULT.md), then the final chain.
- Ledger: this file, scratch/p2d/STATE.md, hive progress reports.
- No note-derived content: code, scripts, public PeTTaChainer fixture outputs, timings, ids and counts; the wmtm workload
  uses the synthetic fixture and only timing lines appear.
