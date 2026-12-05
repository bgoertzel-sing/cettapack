# rev1 F2: base_rate_acceptance_game (accepted?) routed native

Root cause: accept-tv calls (query 800 ...) inside an (= ...) body, so gen_t3_wrap
(top-level !query only) found 0 queries. Also the R1Q exporter's base-rate fold
handled only Inheritance, so the inversion of signalRule_* (unary (XGood $s)) could
not fire, which left 0 AcceptContract nodes.

Fix (export_kb3s2_R1U.py = R1Q + unary base-rate fold): this mirrors the
compile.metta base-rate-premise-default else branch (FoldAll facts matching the
generalised pattern, BaseRateAcc, BaseRateTv = wsum/csum, csum/(csum+800)). It
also adds the one-step CTV modus-ponens atoms the chainer already has in space
when the fold fires.
CAVEAT: the fold order (facts first, then the derived atoms sorted by strength,
high to low) was fitted to the chainer trace (ordtest3.out), not derived from
chainer source. Float sums depend on that order.

Evidence:
- k3.txt vs ch.txt: 6/6 accept-tv bit-equal to the chainer.
- pilot.out: s2t5_brag.metta, where accept-tv goes native via cettapack_pln_answers
  with chainer fallback: 6/6 tests pass, 6 native answers, 0 cpu/fold fires
  (the chainer is never used), rc=0, 454 ms vs 8083 ms for the t3 chainer run
  (single run, not paired).
- regress_R1Q_R1U.log: R1U dag byte-identical to R1Q on all 11 w1 examples + s0_w2_wmtm.
