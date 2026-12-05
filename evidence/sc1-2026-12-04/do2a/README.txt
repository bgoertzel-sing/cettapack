Do 2a: exporter speedup (bench/s1/kernel/export_kb3.py), output byte-identical.
Changes: semi-naive grounding (each round joins only tuples with >=1 atom new since the last round, enumerated in the naive order, so D/DAG order is unchanged); ex/inv loops skip atoms already seen; fold_br memo (KB facts fixed after parse); cands() second index on (arity, head, position, constant), lists in pool order; isv via type check.
Profile before (cProfile, w2): 28.7M top-level match() calls, 80% of time in match/isv; naive fixpoint re-joined everything each round.
Result (this host, load ~8-10, PYTHONHASHSEED=0, single run): 13/13 workloads dag+map+stderr BYTE_EQ vs Do 8 exporter (043e1a7). w2 s0_w2_wmtm 28963 -> 5727 ms (semi-naive only) -> 1494 ms (plus index). w3 896 -> 309 ms.
Seeds 1/7/42 on w2, w3, smokes give the same bytes as seed 0; the 2 suite cases (test_explicit_exists, test_forward_backward_compose) equal the old exporter at seeds 0 and 1.
This is the Python exporter; acceptance 4 (w2 in-process export <=3 s) is to be re-measured on vm2 through the in-process path.
