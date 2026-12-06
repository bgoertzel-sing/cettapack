# cetta-sc1: in-process export (patch 0014, sc-p1 Do 2b)

Base: CeTTa a9b3a811 plus everything in upstream/cetta-s2/README.md, including 0013. Then apply 0014 (this dir).

0014 adds the export step to the CeTTa process, so a PLN program can be loaded without running Python:
- src/cettapack_export.c, src/cettapack_cpx_term.{c,h}, src/cettapack_cpx_util.{c,h}: a C port of
  cettapack bench/s1/kernel/export_kb3.py. Its source of truth is bench/sc1/cpx/cpx_exp.c (since p2a; before
  that bench/sc1/cx). bench/sc1/cpx/mk_patch0014.py regenerates the export.c hunk from it (--check reports a
  stale patch). p2a: the patch content is byte-identical to the Python exporter (dag, map and UNSUPPORTED lines)
  on the 13 workloads, the 2 suite cases and w4, including the v3.2 labels (inverted R with PA PB, br_prov) and
  the step-0 per-query KB snapshots. It does NOT port P9 (base-rate fold F and inversion U): a program whose
  python export uses F/U differs, so such programs must not be routed through the in-process export until P9 is
  ported. (sc-p1: 15 + 74 programs, evidence/sc1-2026-12-04/do2b, against the exporter of that time.)
  p2b: P5 (marginal op J, And-goal frontier) and P7a/b (Compute, FoldAll) are not ported either: a program whose
  python export contains a J node or a P7 cpu leaf differs from the C export and must not use the in-process export
  until they are ported. The 13 1a workloads and w4 contain neither (their python exports are byte-identical to p2a's,
  evidence/p2b-2026-12-06/identity).
- src/cettapack_pln.{c,h}: cpln_load_buf(dag,n,map,n) loads from memory with the same parsers via fmemopen.
  cpln_export_load_text / cpln_export_load_file export a program and load the result.
- src/petta_libpl.c: a foreign predicate, cettapack_pln_export_load(+Path), next to cettapack_pln_load/2.
  It writes the UNSUPPORTED lines to stderr.
- Makefile: three sources added to LIB_PROLOG_SRC.
The exporter state is reset on every call (cpx_reset), so repeated exports in one process give the same
bytes. This is checked under ASan with t_exp2.c.
