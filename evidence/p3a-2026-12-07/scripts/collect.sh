#!/bin/sh
# p3a: copy the evidence into the repo (evidence/p3a-2026-12-07). Run after post.sh.
. /home/openclaw/research-agent/projects/cettapack/scratch/p3a/env.sh
E=$W/evidence/p3a-2026-12-07; mkdir -p $E/scripts $E/acceptance $E/certs/suite $E/certs/1a $E/served $E/w134 $E/brag $E/seeds $E/independence $E/answerpath $E/vs $E/flagsoff $E/fixtures $E/tests $E/pilot $E/empty_pack $E/census $E/profile $E/logs
cp $D/chain.sh $D/acc_chain.sh $D/flagsoff.sh $D/e2e_run.sh $D/served_run.sh $D/env.sh $D/pilot_suite.sh $D/post.sh $D/collect.sh $E/scripts/ 2>/dev/null
cp $D/chain.log $D/chain_aborted2.log $E/logs/ 2>/dev/null
for f in e2e_rep1.summ.out e2e_rep1.served.out e2e_rep1.served.tsv e2e_rep1.table.md e2e_rep1.log acc_rep1.summ.out acc_rep1.fb.out acc_rep1.tveq.out acc_rep1.proof.out acc_rep1_chain.log; do [ -f $D/$f ] && cp $D/$f $E/acceptance/; done
grep -h '^GATE \|^FINAL \|^COLD \|^P3A_CERT\|^P2H_VERIFY\|^VERIFY \|^GENINC_IDENTITY\|^KEEP \|^COSTDEC .* ROUTE\|^COSTDEC .* KEEP\|VIOLATION\|^# accept' $D/e2e_rep1/log.txt > $E/acceptance/e2e_rep1.key.log
grep -h '^GATE \|^FINAL \|^COLD \|^P3A_CERT\|^P2H_VERIFY\|^VERIFY \|^GENINC_IDENTITY\|^KEEP \|VIOLATION\|^# accept' $D/acc_rep1/log.txt > $E/acceptance/acc_rep1.key.log
for c in $D/e2e_rep1/*/o/*.cert.json; do cp $c $E/certs/suite/; done
for c in $D/acc_rep1/o/*.cert.json; do cp $c $E/certs/1a/; done
cp $D/e2e_rep1.certs.tsv $D/e2e_rep1.certs.out $E/served/ 2>/dev/null
cp $D/w134/answers.tsv $D/w134/packs.tsv $D/w134/dups.txt $D/w134.out $E/w134/ 2>/dev/null; for c in $D/w134/*.cert.json; do gzip -c $c > $E/w134/$(basename $c).gz; done
cp $D/brag/brag.cert.json $D/brag/brag_answers.tsv $D/brag.out $E/brag/ 2>/dev/null
cp $D/seeds/seeds.tsv $D/seeds/confusion.md $D/seeds.list $D/seeds.out $D/seeds_standalone.out $E/seeds/ 2>/dev/null; (cd $D/seeds && tar czf $E/seeds/seed_certs.tgz *.cert.json)
cp $D/indep/independence.json $D/indep.out $E/independence/ 2>/dev/null
cp $D/answerpath/answerpath.tsv $D/answerpath.out $E/answerpath/ 2>/dev/null
cp $D/vs.md $E/vs/ 2>/dev/null
cp $D/flagsoff_same.log $D/flagsoff_maint.log $E/flagsoff/ 2>/dev/null
cp $D/fx/results.txt $D/fx/lookups.txt $E/fixtures/ 2>/dev/null; cp $D/fx/o/fx_dir_*.closedq.log $E/fixtures/ 2>/dev/null; for n in fx_dir_bag_counting fx_dir_set_counting fx_dir_set_bool; do [ -f $D/img_fx/examples/acc_$n.closedq.log ] && cp $D/img_fx/examples/acc_$n.closedq.log $E/fixtures/; done
cp $D/tests/*.log $E/tests/ 2>/dev/null
grep -h 'P3A_CERT\|FORCED_BADCERT\|^FINAL\|DROPPED\|^VERIFY ' $D/pilot2/*/log.txt > $E/pilot/pilot2.key.log 2>/dev/null; cp $D/pilot2.log $E/pilot/ 2>/dev/null
cp $D/empty_pack.out $E/empty_pack/ 2>/dev/null
cp $D/census.out $D/census.tsv $E/census/ 2>/dev/null
cp $D/profile.tsv $D/profile.out $E/profile/ 2>/dev/null
mkdir -p $E/order_rule $E/allanswers; cp $D/order_rule/order_rule.tsv $E/order_rule/; cp $D/reemit.out $D/e2e_rep1.certs_reemit.tsv $D/e2e_rep1.certs_reemit.out $E/served/ 2>/dev/null
cp $D/allans.out $E/allanswers/ 2>/dev/null; cp $D/import_cost.out $D/profile2.list $E/profile/ 2>/dev/null; cp $D/post.log $E/logs/ 2>/dev/null
cp $D/STATE.md $E/logs/STATE.snapshot.md 2>/dev/null
du -sh $E
