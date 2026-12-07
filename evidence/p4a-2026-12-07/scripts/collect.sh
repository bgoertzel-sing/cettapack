#!/bin/sh
# p4a: copy the evidence into the worktree (evidence/p4a-2026-12-07)
. /home/openclaw/research-agent/projects/cettapack/scratch/p4a/env.sh
E=$W/evidence/p4a-2026-12-07; mkdir -p $E/logs $E/acceptance $E/flagsoff $E/fixtures/p2h $E/fixtures/quantum $E/fixtures/quantum_checks_disabled $E/fixtures/partial_stream $E/tests $E/scripts $E/p4a
cp $D/chain.log $D/pilot.log $D/build_k4.log $D/build_tcc.log $E/logs/ 2>/dev/null
grep -h 'P3A_CERT\|FINAL\|CHECKD\|VIOLATION\|FORCED' $D/pilot/log.txt > $E/logs/pilot.key.log 2>/dev/null
for f in e2e_rep1.log e2e_rep1.summ.out e2e_rep1.served.out e2e_rep1.served.tsv e2e_rep1.table.md acc_chain.out acc_rep1_chain.log acc_rep1.summ.out acc_rep1.fb.out acc_rep1.tveq.out acc_rep1.proof.out acc_rep1.accept.out; do [ -f $D/$f ] && cp $D/$f $E/acceptance/; done
grep -h 'P3A_CERT\|P2H_VERIFY\|FINAL\|GATE\|VIOLATION\|DROPPED\|GENINC_IDENTITY\|CKD_TIMEOUT' $D/e2e_rep1/log.txt > $E/acceptance/e2e_rep1.key.log
grep -h 'P3A_CERT\|P2H_VERIFY\|FINAL\|GATE\|VIOLATION\|DROPPED\|GENINC_IDENTITY\|CKD_TIMEOUT' $D/acc_rep1/log.txt > $E/acceptance/acc_rep1.key.log
grep -c 'via=checkd' $D/e2e_rep1/log.txt $D/acc_rep1/log.txt > $E/acceptance/via_checkd.count 2>/dev/null; grep -c 'via=process' $D/e2e_rep1/log.txt $D/acc_rep1/log.txt > $E/acceptance/via_process.count 2>/dev/null
for f in e2e_rep2.log e2e_rep2.summ.out e2e_rep2.served.out e2e_rep2.served.tsv e2e_rep2.table.md rerun.log rerun.sh; do [ -f $D/$f ] && cp $D/$f $E/acceptance/; done
[ -f $D/e2e_rep2/log.txt ] && grep -h 'P3A_CERT\|P2H_VERIFY\|FINAL\|GATE\|VIOLATION\|DROPPED\|GENINC_IDENTITY\|CKD_TIMEOUT\|COSTDEC\|PROBE ' $D/e2e_rep2/log.txt > $E/acceptance/e2e_rep2.key.log
grep -h 'COSTDEC\|PROBE \|explicit_exists .* r[123] ' $D/e2e_rep1/log.txt | grep explicit_exists > $E/acceptance/e2e_rep1.explicit_exists.log
cp $D/flagsoff_same.log $D/flagsoff_maint.log $E/flagsoff/ 2>/dev/null
cp $D/fx/results.txt $D/fx.out $E/fixtures/p2h/ 2>/dev/null; cp $D/qfx/results.txt $D/qfx.out $E/fixtures/quantum/ 2>/dev/null; cp $D/qfx_off/results.txt $D/qfx_off.out $E/fixtures/quantum_checks_disabled/ 2>/dev/null; cp $D/sp.out $D/sp_eval.out $D/sp_eval.py $E/fixtures/partial_stream/ 2>/dev/null
cp $D/tests/*.log $E/tests/ 2>/dev/null
V=$D/ev; cp -r $V/contract $V/contract.out $E/p4a/ 2>/dev/null; rm -rf $E/p4a/contract/cc
mkdir -p $E/p4a/serve; cp $V/*.out $E/p4a/serve/ 2>/dev/null; cp $V/serve/p4a/*.vlog $V/serve/p4a/*.served.out $V/serve/p4a/*.oracle.* $V/serve/p4a/*.cert.json $E/p4a/serve/ 2>/dev/null
mkdir -p $E/p4a/badcert; cp $V/badcert/p4a/*.vlog $E/p4a/badcert/ 2>/dev/null
for f in oracle_check_s0_w2_wmtm.tsv oracle_check_p4a_w2_exact.tsv oracle_values.tsv chainer_b100.json w2_answers.tsv eps_sensitivity.tsv zero_change.tsv zero_change.out recheck_old.out p3a_seeds_regression.tsv seeds.out fifo.out timing.out indep_s0_w2_wmtm.out indep_p4a_w2_exact.out; do [ -f $V/$f ] && cp $V/$f $E/p4a/; done
mkdir -p $E/p4a/seeds; cp $V/seeds/seeds.tsv $V/seeds/confusion.tsv $V/seeds/*.cert.json $E/p4a/seeds/ 2>/dev/null
mkdir -p $E/p4a/independence; cp -r $V/indep_s0_w2_wmtm $V/indep_p4a_w2_exact $E/p4a/independence/ 2>/dev/null
mkdir -p $E/p4a/fifo; for b in take stuck dead real; do grep -h 'P3A_CERT\|FINAL' $V/fifo/run_$b/log.txt > $E/p4a/fifo/run_$b.key.log 2>/dev/null; cp $V/fifo/run_$b.err $E/p4a/fifo/ 2>/dev/null; done
mkdir -p $E/p4a/timing; cp $V/timing/times.tsv $V/timing/ledger.tsv $V/timing/steps.tsv $V/timing/kernel_profile.txt $V/timing/warmup_verify.txt $E/p4a/timing/ 2>/dev/null
python3 $W/bench/sc1/p4a/p4a_timing_summary.py $V/timing > $E/p4a/timing/summary.md 2>&1
cp $D/env.sh $D/chain.sh $D/collect.sh $D/e2e_run.sh $D/served_run.sh $D/acc_chain.sh $D/flagsoff.sh $D/recheck_old.sh $D/mkscripts.sh $E/scripts/
cp $D/img/examples/s0_w2_wmtm.decl $D/img/examples/p4a_w2_*.decl $E/scripts/ 2>/dev/null
du -sh $E
