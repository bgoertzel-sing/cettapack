# cetta-sc1: in-process export (patch 0014, sc-p1 Do 2b)

Base: CeTTa a9b3a811 plus everything in upstream/cetta-s2/README.md, including 0013. Then apply 0014 (this dir).

0014 adds the export step to the CeTTa process, so a PLN program can be loaded without running Python:
- src/cettapack_export.c, src/cettapack_cpx_term.{c,h}, src/cettapack_cpx_util.{c,h}: a C port of
  cettapack bench/s1/kernel/export_kb3.py. Its source of truth is bench/sc1/cx, and it is byte-identical
  to the Python exporter (dag, map and UNSUPPORTED lines) on 15 + 74 programs (evidence/sc1-2026-12-04/do2b).
- src/cettapack_pln.{c,h}: cpln_load_buf(dag,n,map,n) loads from memory with the same parsers via fmemopen.
  cpln_export_load_text / cpln_export_load_file export a program and load the result.
- src/petta_libpl.c: a foreign predicate, cettapack_pln_export_load(+Path), next to cettapack_pln_load/2.
  It writes the UNSUPPORTED lines to stderr.
- Makefile: three sources added to LIB_PROLOG_SRC.
The exporter state is reset on every call (cpx_reset), so repeated exports in one process give the same
bytes. This is checked under ASan with t_exp2.c.
