# In-process routing code (S2 v2)

- pln_wrap2.metta: defines pln-query. It asks the 0013 foreign predicate cettapack_pln_answers for native answers. A non-empty answer gives (route native ...). An empty one (no DAG entry, or a statement on the deny list) gives (route chainer ...), and the PeTTa chainer query runs at the same step budget.
- search_dep.txt (w1) / search_dep_s2.txt (w2): the deny list. These statements have search-dependent base rates and are never answered natively. The exporter writes them out of the .map, so the native lookup returns empty and the query falls back.
- proof_proto2.py, exp_proofs.py, proof_cmp.py: generate the pln-proof facts the wrapper joins answers with, and compare them.
- gen_lib.py: the top-level form splitter used by the gen_*_wrap generators. w1.names: the w1 example list.
Generators and run scripts in bench/s2/eq/* now load these files repo-relatively. Scratch outputs (exported DAGs, generated wrappers, stdout) still go to the work dir /hive/protomega/work/pln-s2/tmp, which is not committed. Only their sha and compare results are committed.
- chainer_only.txt (rev1 F6, cos decision (a)): examples listed here get no native lookup. eq/t3/gen_t3_wrap.py writes the original file unchanged. It lists s0_w2_wmtm.
