# cetta-s2: in-process PLN kernel primitive (patch 0013)

Base: CeTTa a9b3a811. Apply in this order (git am / git apply):
1. upstream/cetta/0001..0004
2. upstream/cetta-s0/0005-fnprof-opt-in-PeTTa-function-profiler
3. upstream/cetta-np/0009-fnprof-Prolog-foreign-call-timing
4. upstream/cetta-np/0010-petta-libpl-opt-in-native-heap_pop
5. upstream/cetta-s2/0013-pln-in-process-... (this dir)

Result = the tree used for the S2 runs (cetta-s2 HEAD 240886472 + 0013 working changes).
0013 adds src/cettapack_pln.{c,h}, src/cettapack_tvf3.h, a Makefile entry and a
petta_libpl.c hook: a PeTTaChainer query is answered by the PLN kernel inside the
same CeTTa process when its (kb, goal) is in scope and not on the deny list;
otherwise it falls through to the chainer (fallback). Patches stay as files.
