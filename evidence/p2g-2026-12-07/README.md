# P2G evidence (t-2026-12-07-cettapack-sc-p2g-edit-fixes)

Branch hive/t-2026-12-07-cettapack-sc-p2g-edit-fixes from cettapack main ec282a1 (P2F merged, PR #35). Host pop-os, nproc 8,
15 GB RAM, shared. Timed runs serialised with flock /tmp/cettapack-bench.lock, except the w4 lineage (own image, run in
parallel with the small-program chains; see RESULT.md limits) and the first w4 gen_lazy pair (w4_geninc/, concurrent arms).
CeTTa: P2C's cetta-sc1 (scratch/p2d/cetta-p2c-final, sha256 40a16c29db2c14b5; P2G patches no CeTTa source). t_cc: P2E's
(1e3e0fea085bea5c). fe_check: P2F's build of the unchanged bench/sc-fe/fe_check.c (binary 3aebc98173d64a76, source
bcbe8b82aaad9ab9); ProtoMegaBot2's fe_check is used only through 'fe_check check' and fe_base.py.
Images (scratch/p2g): img_ed (copy of P2F's edit image; examples/W.metta is overwritten per version and restored from
W.metta.orig), img_w4 / img_w4b (copies for the w4 runs), img (P2F's suite image), img_acc (rebuilt by acc_chain.sh).
Design: docs/p2g-edit-fixes.md. Results: RESULT.md.

## Code (bench/sc1/accept)
- accept_p2f.sh (the only existing file changed; all changes inside P2F_EDIT=1 branches): capexp.out per version (item 1);
  P2G_REBUILD background capture rebuild, rebuilt replay put, rebuilt capture as lineage (item 2); stale KEEP removal;
  P2G_GENINC hook (gen_lazy_inc.py), P2G_GENINC_CHECK identity check after the answer (item 4); p2g fields on the COLD line.
- p2f_synth.py (P2F file, run only with P2F_EDIT=1): P2G_DEPDROP.
- gen_lazy_inc.py, p2g_geninc_cmp.py, p2g_geninc_identity.sh, p2g_delform.py: item 4.
- p2g_editgen.py (rule), p2g_chain.sh (lineage harness), p2g_table.py (tables + checks), p2g_rbcmp.py (rebuild on/off): item 3.
- p2f_mm_summ.py (P2F table script): capexp column per round and KEEP lines.

## Commands (scripts/ holds copies; env.sh sets LD_LIBRARY_PATH, TCC, FE_CHECK)
- identity: sh bench/sc1/accept/p2g_geninc_identity.sh OUT IMG GENID_DIR FILES (suite: scratch/p2b/img, scratch/p2f/genid2_suite;
  1a: scratch/p2b-v2/img, scratch/p2f/genid2_1a) -> identity/.
- run_all.sh, first pass (run_all.pre_depdrop.log): existential_residual chain with P2F's carry only -> chains_pre_depdrop/
  (2 wrong first answers, caught, no HIT); stopped, P2G_DEPDROP added (5a62703).
- run_all.sh, second pass (run_all.log): SMALL chains (existential_residual K=10, base_rate K=14, stationops K=3, and K=1 for
  direct, smokes, toothbrush, machine_failure_inversion, raveninduction(+implication), deductionrevision, flyingraven: their
  broken-program rows); w3 K=5 (started at 5a62703; the DEPDROP compound-name bug stopped it at v1 -> chains_aborted/; fixed in
  bd6c4d4 and restarted), w3 with P2G_REBUILD=0 K=4 -> chains_rb0/; mm.sh -> mm/; served_run.sh -> e2e_rep1; acc_chain.sh -> acc;
  flagsoff.sh; joint tests.
- w4_run.sh (parallel, img_w4): w4 lineage K=3, TMO 3600, WORKCHECK=0, P2E arm on v1 -> chains/chains_w4__s1_w4.
- w4_geninc.sh: first gen_lazy off/on pair (concurrent arms; overlapped e2e_rep1).
- phase2.sh (after cc9b650, the rebuild exit-status rule): mm2 (smokes control e10, mm_sm e9), broken_rerun.sh (rows again; the
  first attempt lacked IMG: logs/broken_rerun.noimg.log), served_run.sh -> e2e_rep2 (quiet host), flagsoff again, w4_geninc2.sh
  (sequential gen_lazy off/on pair). mm3: smokes control with P2G_DEPDROP=0.
- tables: python3 bench/sc1/accept/p2g_table.py tables/edits <chain dirs>; p2g_rbcmp.py; p2f_mm_summ.py mm|mm2|mm3.

## Layout
tables/ (edits.md/tsv: every version + per program + broken + candidates + checks; w3_rebuild.md; mm*.md; er_pre_depdrop.*),
chains/ (per chain: run.log, gen.tsv, warm.tsv, cands.txt (form indices), per arm log.txt + vlog/p2f.json/fecheck/geninc.err/
gen.log; printed outputs only as sha256), mm/, identity/, acceptance/ (summaries + key log lines), flagsoff/, tests/, survey/
(single deletions, plain rc), w4_geninc/, logs/, scripts/. No .metta files, no program text, no printed outputs.
