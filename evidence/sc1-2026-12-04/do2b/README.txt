Do 2b part 1: C port of bench/s1/kernel/export_kb3.py (bench/sc1/cx/cpx_*.c), the core of the in-process export.
Python exporter (1bc2819) is the oracle: same dag, map and UNSUPPORTED stderr bytes.
run_cmp.log: 13 workloads + 2 suite cases, 15/15 BYTE_EQ; w2 219 ms, w3 73 ms (this host, loaded, single run).
run_cmp2.log: 55 invalidation-test edited KBs + all PeTTaChainer examples, EQ=74 DIFF=0.
t_repr.log: py_repr_double vs Python repr on 8021 doubles, identical.
ASan run on smokes clean after the ix_build realloc fix. Build: gcc -O2 -ffp-contract=off t_exp.c cpx_exp.c cpx_term.c cpx_util.c -lm.
Scripts use tmp/scp1 scratch paths (inputs: s0/, img/examples, suite/, inv/).
Next: CeTTa patch 0014 wires cpx_export into petta_libpl.c with cpln_load_buf.
