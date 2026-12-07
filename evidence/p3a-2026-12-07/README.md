# P3A evidence (t-2026-12-07-cettapack-sc-p3a-certificates)

Branch hive/t-2026-12-07-cettapack-sc-p3a-certificates, from P2H's branch at 916651e (P2H passed review, not merged; main
is f21d9f5). Host pop-os (8 cores, 15 GB, shared). Design: docs/p3a-certificates.md. Numbers: RESULT.md.

## Builds and inputs

- t_cc (this branch: the vacuous scope of empty packs in cpx_cache.c): `gcc -O2 -ffp-contract=off -Wall -o scratch/p3a/t_cc t_cc.c cpx_cache.c cpx_exp.c cpx_term.c cpx_util.c -lm` in
  bench/sc1/cpx; sha256 b3cd45f4945f5597.
- t_cert (the kernel-side witness; bench/sc1/cert/t_cert.c includes the in-process kernel source of the image's build tree):
  `gcc -O2 -ffp-contract=off -I$C -o scratch/p3a/t_cert t_cert.c $C/cettapack_export.c $C/cettapack_cpx_term.c $C/cettapack_cpx_util.c -lm`
  with C=scratch/p2c/build/cetta-sc1/src (the tree that built the image's cetta, sha 40a16c29db2c14b5); sha256 1dd658e3291757eb.
- Images (copies, never P2H's builds in place): scratch/p3a/img (from scratch/p2h/img, the suite image), img_acc (from
  scratch/p2h/img_acc_rep1, the 1a image), img_ed (from scratch/p2h/img_ed, flags off), img_fx (from img, fixtures); acc_*
  files removed. cetta 40a16c29db2c14b5 in all; tv_formulas.metta sha256 47cc63d87fafa144ae9db05e48fd1718342256ba675aa964682a0f8f5c5a7d92.
- fe_check: P2H's scratch/p2h/fe_check (3aebc98173d64a76), used through its interface. t_cc_main (flags off, MODE=maint):
  P2H's build from f21d9f5's source (1e3e0fea), read only.

## Commands (scripts/ holds copies; env.sh sets LD_LIBRARY_PATH, TCC, FE_CHECK, P3A_TCERT)

- scripts/chain.sh (detached): pilot (3 programs, P3A_FORCE_BADCERT on one), suite RUNS=3 (served_run.sh -> e2e_run.sh ->
  accept_p2f.sh with P2F_EDIT=1, P2H and P3A defaults on), 1a RUNS=3 (acc_chain.sh), flags off (flagsoff.sh MODE=same and
  MODE=maint), fixtures (bench/sc1/contracts/p2h_fixtures.sh, unchanged, on img_fx), joint tests (make; python3 -m
  unittest in kernel/joint_bounds and kernel/joint). Every timed step ran under flock /tmp/cettapack-bench.lock,
  sequentially.
- scripts/post.sh: served-id certificate check (p3a_served_certs.py), w1/w3/w4 (p3a_w134.py), brag (p3a_brag.py), seeds
  (p3a_seed.py, 10 per kind, seed 20261207) and the standalone order-rule run, empty-pack demo (p3a_empty_pack.sh),
  census (p2h_census.py), independence (p3a_independence.py), Vs table (p3a_vs_table.py), answer-path timing
  (p3a_answerpath.py, 8 programs x 3 repetitions x 2 arms, 20 warm lookups each; under the lock), phase profile
  (p3a_profile.py, 3 repetitions; under the lock).
- scripts/collect.sh copies the outputs here.

## Sanity-gate ledger (docs/EXPERIMENT_SANITY_GATE.md)

| check | expected | observed |
|---|---|---|
| known-answer canary through the production path | direct's three answers certified with (STV 0.2501166485375841 0.9230240565975534) and (... 0.9230240245003262), the chainer's printed values, ACCEPT | pilot/pilot2.key.log: P3A_CERT e2e_direct ACCEPT answers=3; the certified bits equal the capture's kernel list and the chainer's answers |
| bad-certificate canary through the production path | P3A_FORCE_BADCERT=e2e_base_rate_cache: 1 ulp on an answer -> REJECT TV_MISMATCH, replay and key dropped, FINAL chainer | pilot/pilot2.key.log: P3A_CERT_REJECT ... TV_MISMATCH, DROPPED, FINAL state=chainer verify=MISMATCH |
| per-unit structural check | the router refuses to put a pack whose certificate is not accepted (emitter failure included) | vcommit: p3a_cert returns non-zero -> the DIFF branch (accept_p2f.sh) |
| per-unit structural check (certificates) | every certificate: schema, self hashes, signature, deps, rule IDs, scopes, DAG binding, order rules, side conditions, recomputed values | the replayer's checks 1-9 (docs/p3a-certificates.md section 3) |
| pilot before the long runs | 3 programs, then the chain | pilot2 (18:33Z) before the suite (18:33Z-) |
| reruns and stops | two chain launches stopped within minutes, before the acceptance runs, to finish the replayer (independence check findings) | logs/chain.log is the third launch (head 64887d1, dirty 0) |
| post-run fix | emitter log parsing (1346404): the chainer reference was missing for 5 served ids; certificates re-emitted from the run's artifacts | served/reemit.out: identical apart from the added references, 39/39 ACCEPT |
| failure modes | a replayer that copies kernel code (independence check), one that accepts a permuted order (seeds fold_perm, value-identical cases included), one that accepts nothing (null control) | independence/, seeds/ |
