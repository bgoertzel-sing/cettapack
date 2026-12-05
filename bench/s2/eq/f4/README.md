# F4: existential_residual key mismatch
Cause: the exporter writes one KB snapshot per query (existentialExampleKb@q0..q4). The C lookup does an exact strcmp, and the wrapper passed the plain kb, so all 5 queries missed and fell back to the chainer.
There was a second bug: pln-proof facts were keyed by statement only, and q1/q3 (and q2/q4) share a statement with different proofs, so a native answer joined 2 proofs.
Fix: pln-query-k (native key kb@qN, chainer uses the plain kb) and snapshot-scoped pln-proof-k/pln-join-k in inproc/pln_wrap2.metta. gen_t3_wrap_ord.py emits them when the .map has @q keys (only existential_residual among the tmp/t3 maps).
Result: rc=0, 364 ms, 5/5 route native, and all 5 answer lines are byte-equal to the chainer run (f4_nat.lines vs f4_ch.lines, f4cmp.txt).
