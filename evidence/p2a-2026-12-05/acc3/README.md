# p2a: 1a acceptance re-run, RUNS=3, final code (after the open-query rule)
- summ.txt: 13/13 workloads gate PASS in all 3 rounds (39/39). Router floor 1.00x (non-routed files run the chainer),
  smallest routed speedup 1.24x (direct; was 6.67x in v3.2: its 2 open queries now stay on the chainer by rule (iii)).
  Sum of medians: chainer 127855 ms, router 42730 ms -> 2.99x warm.
- fb.txt: forced-fallback gate 11/11 FB_GATE_PASS, diff_lines=0.
- tveq.txt: TV-EQ 14/14 on routed queries; 0 partial, 0 stream-refused.
- proof.txt: offline proof-text check, now run over all 13 names (v3.2 listed only routed ones). Every routed query's proof
  text appears verbatim in the chainer output. The 17 misses are flyingraven 3 and s0_w2_wmtm 14: both not routed, and the
  missing proofs are (?X rev), i.e. the kernel has no native proof, so nothing is served from the kernel there.
