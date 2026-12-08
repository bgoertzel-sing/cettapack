#!/bin/sh
# p4b: copy the evidence into the worktree (evidence/p4b-2026-12-07)
. /home/openclaw/research-agent/projects/cettapack/scratch/p4b/env.sh
E=$W/evidence/p4b-2026-12-07; mkdir -p $E/logs $E/acceptance $E/flagsoff $E/fixtures/p2h $E/fixtures/quantum $E/fixtures/partial_stream $E/tests $E/scripts $E/exporter $E/w2 $E/p4a_checks
cp $D/chain.log $D/pilot.log $D/build_k4.log $D/build_tcc.log $E/logs/ 2>/dev/null
grep -h 'P3A_CERT\|FINAL\|CHECKD\|VIOLATION\|FORCED' $D/pilot/log.txt > $E/logs/pilot.key.log 2>/dev/null
for f in e2e_rep1.log e2e_rep1.summ.out e2e_rep1.served.out e2e_rep1.served.tsv e2e_rep1.table.md acc_chain.out acc_rep1_chain.log acc_rep1.summ.out acc_rep1.fb.out acc_rep1.tveq.out acc_rep1.proof.out acc_rep1.accept.out e2e_rep2.log e2e_rep2.summ.out e2e_rep2.served.out e2e_rep2.served.tsv e2e_rep2.table.md rerun.log; do [ -f $D/$f ] && cp $D/$f $E/acceptance/; done
for r in e2e_rep1 acc_rep1 e2e_rep2; do [ -f $D/$r/log.txt ] && grep -h 'P3A_CERT\|P2H_VERIFY\|FINAL\|GATE\|VIOLATION\|DROPPED\|GENINC_IDENTITY\|CKD_TIMEOUT' $D/$r/log.txt > $E/acceptance/$r.key.log; done
cp $D/flagsoff_same.log $D/flagsoff_maint.log $E/flagsoff/ 2>/dev/null
cp $D/fx/results.txt $D/fx.out $E/fixtures/p2h/ 2>/dev/null; cp $D/qfx/results.txt $D/qfx.out $E/fixtures/quantum/ 2>/dev/null; cp $D/sp.out $E/fixtures/partial_stream/ 2>/dev/null
cp $D/tests/*.log $E/tests/ 2>/dev/null
# exporter: Py vs C (before = main 572cf8d's exporters, after = this branch), before/after Python exports, regression values
cp $D/logs/cmp_before.out $D/logs/cmp_after.out $D/logs/blowup_c_noulimit.txt $E/exporter/ 2>/dev/null
cp $D/cmp_before/corpus.tsv $E/exporter/ 2>/dev/null
cp $D/regress.tsv $D/xcheck_exactctx.txt $E/exporter/ 2>/dev/null
mkdir -p $E/exporter/regress; for f in $D/regress/*.before.k3 $D/regress/*.after.k3 $D/regress/*.before.k4 $D/regress/*.after.k4 $D/regress/*.proof; do cp $f $E/exporter/regress/; done 2>/dev/null
mkdir -p $E/exporter/w2; cp $D/w2/old.dag $D/w2/old.map $D/w2/u2.dag $D/w2/u2.map $D/w2/ex.dag $D/w2/ex.map $E/exporter/w2/ 2>/dev/null
# w2 vs the chainer
cp $D/w2_table.tsv $D/w2_witness.tsv $D/w2_tvdrift.txt $E/w2/ 2>/dev/null; mkdir -p $E/w2/chain $E/w2/contain $E/w2/prod
for f in $D/chain/*.out; do tail -1 $f > $E/w2/chain/$(basename $f); done; cp $D/chain/*.rc $D/chain/*.time $E/w2/chain/ 2>/dev/null; cp $D/chain/header.metta $D/chain/queries.txt $E/w2/chain/
cp $D/w2t/*.contain $E/w2/contain/ 2>/dev/null; cp $D/prod/*.out $D/prod/contain.txt $E/w2/prod/ 2>/dev/null
# P4A checks on the fixed DAG (the chain's run)
V=$D/evc; cp $V/*.tsv $V/*.out $E/p4a_checks/ 2>/dev/null; mkdir -p $E/p4a_checks/serve $E/p4a_checks/seeds $E/p4a_checks/timing
cp $V/serve/p4a/*.vlog $V/serve/p4a/*.served.out $V/serve/p4a/*.oracle.* $V/serve/p4a/*.cert.json $E/p4a_checks/serve/ 2>/dev/null
cp $V/seeds/seeds.tsv $V/seeds/confusion.tsv $E/p4a_checks/seeds/ 2>/dev/null
cp $V/timing/times.tsv $V/timing/ledger.tsv $V/timing/steps.tsv $V/timing/kernel_profile.txt $E/p4a_checks/timing/ 2>/dev/null
python3 $W/bench/sc1/p4a/p4a_timing_summary.py $V/timing > $E/p4a_checks/timing/summary.md 2>&1
cp $D/env.sh $D/chain.sh $D/collect.sh $D/e2e_run.sh $D/served_run.sh $D/acc_chain.sh $D/flagsoff.sh $D/mkscripts.sh $D/run_py_corpus.sh $E/scripts/
du -sh $E
