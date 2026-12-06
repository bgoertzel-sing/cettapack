# cetta-sc1: in-process export (patch 0014, sc-p1 Do 2b)

Base: CeTTa a9b3a811 plus everything in upstream/cetta-s2/README.md, including 0013. Then apply 0014 (this dir).

0014 adds the export step to the CeTTa process, so a PLN program can be loaded without running Python:
- src/cettapack_export.c, src/cettapack_cpx_term.{c,h}, src/cettapack_cpx_util.{c,h}: a C port of
  cettapack bench/s1/kernel/export_kb3.py. Its source of truth is bench/sc1/cpx/cpx_exp.c (since p2a; before
  that bench/sc1/cx). bench/sc1/cpx/mk_patch0014.py regenerates the export.c hunk from it and (p2c) the
  cettapack_cpx_term/util hunks from bench/sc1/cpx/cpx_term.{c,h}, cpx_util.{c,h} (--check reports a stale patch). p2a: the patch content is byte-identical to the Python exporter (dag, map and UNSUPPORTED lines)
  on the 13 workloads, the 2 suite cases and w4, including the v3.2 labels (inverted R with PA PB, br_prov) and
  the step-0 per-query KB snapshots. It does NOT port P9 (base-rate fold F and inversion U): a program whose
  python export uses F/U differs, so such programs must not be routed through the in-process export until P9 is
  ported. (sc-p1: 15 + 74 programs, evidence/sc1-2026-12-04/do2b, against the exporter of that time.)
  p2b: P5 (marginal op J, And-goal frontier) and P7a/b (Compute, FoldAll) are not ported either: a program whose
  python export contains a J node or a P7 cpu leaf differs from the C export and must not use the in-process export
  until they are ported. The 13 1a workloads and w4 contain neither (their python exports are byte-identical to p2a's,
  evidence/p2b-2026-12-06/identity).
  p2c: P9 (F, U), P5 (J, frontier, same-source pools), P7 (Compute, FoldAll, cycle check, budget floor), the p2c
  proof-form labels (pool, cpu fold) and the stratified ground_fold are ported: the C export is byte-identical (dag,
  map, REFUSED and UNSUPPORTED lines) to export_kb3.py on the p2c corpus (96/96 comparable files: suite, 1a, w4, the
  fbx/fbx9 fallback fixtures; scratch/p2c/cpx/cmp_final.txt), also with K3_P2C=0 and K3_FOLD_STRAT=0 (the C export
  reads the same K3_* environment variables). Not comparable: tests/test_backward_open_query_results (its grounding
  grows exponentially; the Python export times out). The C export has a memory budget the Python one lacks:
  CPX_MAX_MB (default 4096, 0 = none); past it the export returns -1 with CPX_MEMORY_LIMIT on stderr and an empty
  DAG (that file stops there after ~8 s).
- src/cettapack_pln.{c,h}: cpln_load_buf(dag,n,map,n) loads from memory with the same parsers via fmemopen.
  cpln_export_load_text / cpln_export_load_file export a program and load the result.
- src/petta_libpl.c: a foreign predicate, cettapack_pln_export_load(+Path), next to cettapack_pln_load/2.
  It writes the UNSUPPORTED lines to stderr.
- Makefile: three sources added to LIB_PROLOG_SRC.
The exporter state is reset on every call, so repeated exports in one process give the same bytes. p2c: every
allocation of an export is tracked (cpx_track) and released when it ends, including what a refusal (longjmp) unwinds
past. Checked under ASan/UBSan/LSan with bench/sc1/cpx/p2c_asan.sh (t_exp per file, t_exp2 repeated exports).
