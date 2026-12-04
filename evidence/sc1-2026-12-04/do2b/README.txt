Do 2b part 1: C port of export_kb3.py (bench/sc1/cpx/), the exporter for the in-process path (patch 0014 packages it into CeTTa).
cmp_15.log: 13 workloads + 2 suite cases, dag/map/stderr byte-identical to the Python exporter (1bc2819); w2 219 ms, w3 73 ms (this host, loaded).
cmp_corpus74.log: 55 edited KBs from the acceptance-5 run + all PeTTaChainer b0e24f9b examples: EQ=74 DIFF=0.
repr_8021.log: py_repr_double == Python repr(float) on 8021 values (edge cases, random, random bit patterns).
Build: gcc -O2 -ffp-contract=off t_exp.c cpx_exp.c cpx_term.c cpx_util.c -lm (no FMA contraction: TV arithmetic must match CPython bit for bit). ASan clean on smokes.
