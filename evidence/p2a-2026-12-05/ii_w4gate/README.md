# p2a (ii): w4 whole-file gate re-run
- w4_gate_log.txt: bench/sc1/accept/w4_gate.sh RUNS=3 with the P9 exporter (gen_lazy at 44a0d7e): capture_expanded_vs_ref=EQ,
  replay r1-r3 rc=0, stdout byte-equal to evidence/s1-2026-12-01 w4 reference, sig HIT, GATE=PASS 3/3 (replay 2.7-4.0 s).
- w4_regate_log.txt: bench/sc1/accept/w4_regate.sh (new) re-runs only the replay half on the final router code (gen_lazy c8ec6d7),
  reusing the gate run's capture. Valid because the capture program is byte-identical (checked by the script: SAME).
  The routed file differs only by the unused 4-line pln-qo definition (w4 has 0 open queries, regen_gen.log). GATE=PASS 3/3.
