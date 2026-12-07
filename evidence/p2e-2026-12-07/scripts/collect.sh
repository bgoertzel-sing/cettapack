#!/bin/sh
# p2e: copy the chain's evidence into the worktree (evidence/p2e-2026-12-07) and build the tables.
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p2e; D=$P/scratch/p2e; E=$W/evidence/p2e-2026-12-07; T=$W/bench/sc-cov
mkdir -p $E/e2e $E/cold $E/mismatch $E/acc $E/identity $E/tests $E/scripts
for k in 1 2 3; do cp $D/e2e_rep$k/log.txt $E/e2e/rep$k.accept_log.txt; for x in log summ.out served.out served.tsv served_p2dcounter.out served_p2dcounter.tsv table.md; do cp $D/e2e_rep$k.$x $E/e2e/rep$k.$x 2>/dev/null; done; done
cp $D/e2e_par/log.txt $E/cold/par.accept_log.txt; cp $D/pilot1/log.txt $E/cold/pilot1.log.txt 2>/dev/null; cp $D/e2e_next/log.txt $E/cold/next.accept_log.txt
for k in 1 2 3; do python3 $T/p2e_cold_table.py $D/e2e_par/log.txt $D/e2e_rep$k/log.txt 'P2D (par)' "P2E bg (repeat $k)" > $E/cold/cold_bg_rep$k.md; done
python3 $T/p2e_cold_table.py $D/e2e_par/log.txt $D/e2e_next/log.txt 'P2D (par)' 'P2E next' > $E/cold/cold_next.md
python3 $T/p2e_stability.py $D/e2e_rep1/log.txt $D/e2e_rep2/log.txt $D/e2e_rep3/log.txt > $E/e2e/stability.md
mkdir -p $E/e2e/v1; for k in 1 2; do cp $D/e2e_v1_rep$k/log.txt $E/e2e/v1/rep$k.accept_log.txt; for x in summ.out served.out served.tsv table.md; do cp $D/e2e_v1_rep$k.$x $E/e2e/v1/rep$k.$x; done; done
python3 $T/p2e_stability.py $D/e2e_v1_rep1/log.txt $D/e2e_v1_rep2/log.txt > $E/e2e/v1/stability_v1.md
cp $D/noise.txt $E/e2e/; cp $D/final_chain_v1.log $E/scripts/
for t in mm1 mm2 pilot_next_mm; do cp $D/$t/log.txt $E/mismatch/$t.log.txt; cat $D/$t/*.accept.out | grep '^!!!' > $E/mismatch/$t.stderr_loud.txt; done
cp $D/mm_keycheck.txt $E/mismatch/
cp $D/acc/log.txt $E/acc/accept_log.txt; for x in summ.out fb.out tveq.out proof.out; do cp $D/acc.$x $E/acc/; done; cp $D/acc_chain.log $E/acc/
cp $D/genid_run.log $D/genid_suite.log $D/genid_1a.log $E/identity/ 2>/dev/null
cp $D/tests_final/*.log $E/tests/ 2>/dev/null
cp $D/final_chain.sh $D/final_chain.log $D/served_run.sh $D/e2e_run.sh $D/acc_chain.sh $D/genid_run.sh $D/collect.sh $E/scripts/
cp $D/e2e_rep3.served_final.out $D/e2e_rep3.served_final.tsv $E/e2e/; cp $E/../../docs/p2e-verify-cost.md /dev/null
echo COLLECT_DONE
