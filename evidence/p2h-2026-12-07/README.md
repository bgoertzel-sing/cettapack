# P2H evidence (t-2026-12-07-cettapack-sc-p2h-contracts)

Branch hive/t-2026-12-07-cettapack-sc-p2h-contracts from cettapack main f21d9f5 (P2G merged, PR #37). Host pop-os, nproc 8,
15 GB RAM, shared (a pop-upgrade process held about one core throughout). Timed runs serialised with
flock /tmp/cettapack-bench.lock and run detached (scratch/p2h/chain.sh, chain2.sh). Design: docs/p2h-contracts.md.
Results: RESULT.md. The host's `date -u` is used for every time stamp here.

## Binaries and images
- t_cc: built from this branch, `gcc -O2 -ffp-contract=off -Wall -o scratch/p2h/t_cc t_cc.c cpx_cache.c cpx_exp.c cpx_term.c
  cpx_util.c -lm` in bench/sc1/cpx (sha256 ffc98c4cb9420d24). The same command on f21d9f5's source reproduces P2G's t_cc byte for
  byte (1e3e0fea085bea5c, scratch/p2h/t_cc_main), which the flags-off maint comparison uses for main.
- CeTTa: P2C's cetta-sc1 (scratch/p2d/cetta-p2c-final, sha256 40a16c29db2c14b5). P2H patches no CeTTa source.
- fe_check: P2F's build of the unchanged bench/sc-fe/fe_check.c (3aebc98173d64a76), copied to scratch/p2h/fe_check, used only
  through `fe_check check` by the router's P2F path.
- Images (scratch/p2h): img (copy of P2G's suite image), img_fx (copy of img, for the fixtures), img_ed (copy of P2G's edit
  image, for flags off and the lineage), img_acc_rep1 (built by make_image.sh in acc_chain.sh).

## Code
- bench/sc1/contracts/registry.txt: rule registry (DAG ops/label classes -> kind, scope), fold registry (kind, order,
  order source), defaults (contract ordered-stream, weight counting).
- bench/sc1/cpx/cpx_cache.c, t_cc.c: --decl (key component "decl"; decl.json + manifest "p2h" at export), --require/--use (the
  load check; status REFUSED). Without --decl: unchanged.
- bench/sc1/contracts/p2h_decl.py: independent re-derivation (verify), coverage check mirror, merge legality (dedup only in
  Bool), the final-stv observation.
- bench/sc1/sigcache.py: --decl/--require parity (the router's EXPORTCMP entries carry the declaration).
- bench/sc1/lazy/mk_replay.py: P2H_DECL -> contract-dependent answer comparison; dedup refused unless weight bool.
- bench/sc1/accept/accept_p2f.sh: P2H_CONTRACT (default 1 with P2F_EDIT=1): lookups with --decl --require ordered-stream
  --use closed, P2H_REFUSED -> chainer, P2H_DECL for mk_replay, background decl verify before put (P2H_DECL_MISMATCH drops),
  P2F lineage only with an unchanged declaration, COLD fields p2h_load, p2h_load_us, p2h_verify.
- tools/cpkc.py + packs/*/manifest.json: the M1 packs' declaration (x_cettapack.p2h); packs/target_expressed/certificate.metta:
  manifest-sha256 line updated to the new manifest.
- bench/sc1/contracts/p2h_census.py (census), p2h_fixtures.sh (+ p2h_unwrap_tests.py, p2h_seed_dup.py), p2h_brag_order.py,
  p2h_overhead.py.

## Commands (scripts/ holds copies)
- unit: t_cc --decl on all 40 suite programs (scratch/p2h/t1): C decl.json == p2h_decl.py re-derivation 40/40, closed lookups
  accepted 40/40, open lookups refused 40/40, load check 10-30 us; census over those entries: unit/census_unit_t1.out.
- pilot: `sh e2e_run.sh pilot1 1 direct negated_facts base_rate_cache` (router, RUNS=1).
- chain.sh rep1: served_run.sh e2e_rep1 3 (suite); acc_chain.sh with CETTA=scratch/p2d/cetta-p2c-final TAG=acc_rep1 (1a);
  flagsoff.sh MODE=same and MODE=maint; joint_bounds and joint unittests (make; python3 -m unittest).
- p2h_fixtures.sh fx1 (first version) and fx2 (printing variants), each under the lock with IMG=img_fx.
- chain2.sh: fixtures fx2, served_run.sh e2e_rep2 3, phase2.sh rep2: p2h_overhead.py (40 suite programs), w4 cold build +
  verify cost, p2g_chain.sh existential_residual 2 (P2F lineage with P2H on), census.
- brag: `python3 bench/sc1/contracts/p2h_brag_order.py bench/s2/eq/f2/r1u.dag brag/brag_fold_order.json`.

## Sanity gate (docs/EXPERIMENT_SANITY_GATE.md)
1. Known-answer canary through the production path: pilot1 (direct routed, negated_facts kept by cost, base_rate_cache routed,
   as P2G; p2h_load OK, P2H_VERIFY OK); for the refusal path, fixture C1a (a pack declared weaker than ordered-stream is
   refused at load and the file's printed output equals the plain run's).
2. Per-unit structural checks in code: the router's background P2H_VERIFY (independent re-derivation before put; a mismatch
   drops the key), every round's byte gate, and the census (fails on any pack missing a field, any unregistered rule, a
   decl.json that differs from its re-derivation, or a duplicated answer node in a counting pack). The fixtures' seeded packs
   are the census's negative control (flagged).
3. Failure modes per field: contract/weight missing or invalid -> census FAIL and load check "decl-invalid"; a scope
   "unknown" (an op the registry lacks) -> census FAIL and refusal everywhere; decl.json edited after export -> load check
   "decl-sha-mismatch"; registry or override edited -> a new key (component decl), never a silent reuse; a declaration the C
   code derived wrongly -> background P2H_DECL_MISMATCH and census "decl.json != independent re-derivation".
4. Pilot before the long runs: pilot1 (3 programs, RUNS=1) before chain.sh.
5. Ledger: this README and RESULT.md (checks that ran, expected, observed).

## Layout
acceptance/ (suite rep1, rep2 and 1a summaries, tables, served counts, key log lines, lookup statuses), fixtures/fx1 (first
round, wrapped test programs) and fx2 (printing variants: results, router key lines, lookups, closedq/openq decisions, output
sha256 and line counts), census/ (rep2: every acceptance pack + M1; fx2: the fixtures, negative control), overhead/ (table,
samples, w4), flagsoff/, tests/, brag/, lineage/ (P2F lineage with P2H on), unit/, logs/, scripts/. No .metta program text and no printed outputs
except the fixtures' decision lines and line counts; printed outputs appear only as sha256.
