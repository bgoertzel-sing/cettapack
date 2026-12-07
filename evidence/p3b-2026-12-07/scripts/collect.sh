#!/bin/sh
# p3b: copy the evidence into the worktree (evidence/p3b-2026-12-07)
. /home/openclaw/research-agent/projects/cettapack/scratch/p3b/env.sh
E=$W/evidence/p3b-2026-12-07; mkdir -p $E/logs $E/acceptance $E/certs/suite $E/certs/1a $E/coverage $E/references $E/w134 $E/brag $E/w2 $E/fixtures/quantum $E/fixtures/quantum_checks_disabled $E/fixtures/p2h $E/fixtures/partial_stream $E/flagsoff $E/tests $E/timing $E/independence $E/scripts
cp $D/chain.log $D/post.log $D/pilot2.log $E/logs/; grep -h 'P3A_CERT\|FINAL\|CHECKD\|VIOLATION\|FORCED' $D/pilot2/log.txt > $E/logs/pilot2.key.log 2>/dev/null; cp $D/pilot2/checkd.start $E/logs/pilot2.checkd.start 2>/dev/null
for f in e2e_rep1.log e2e_rep1.summ.out e2e_rep1.served.out e2e_rep1.served.tsv e2e_rep1.table.md acc_chain.out acc_rep1_chain.log acc_rep1.summ.out acc_rep1.fb.out acc_rep1.tveq.out acc_rep1.proof.out acc_rep1.accept.out; do [ -f $D/$f ] && cp $D/$f $E/acceptance/; done
grep -h 'P3A_CERT\|P2H_VERIFY\|FINAL\|GATE\|VIOLATION\|DROPPED\|GENINC_IDENTITY' $D/e2e_rep1/log.txt > $E/acceptance/e2e_rep1.key.log
grep -h 'P3A_CERT\|P2H_VERIFY\|FINAL\|GATE\|VIOLATION\|DROPPED\|GENINC_IDENTITY' $D/acc_rep1/log.txt > $E/acceptance/acc_rep1.key.log
cp $D/e2e_rep1/checkd.start $E/acceptance/e2e_rep1.checkd.start 2>/dev/null; cp $D/acc_rep1/checkd.start $E/acceptance/acc_rep1.checkd.start 2>/dev/null
tail -5 $D/e2e_rep1/checkd/replay.log > $E/acceptance/e2e_rep1.checkd_replay.tail 2>/dev/null; grep -c '^CHECKD replay' $D/e2e_rep1/checkd/replay.log > $E/acceptance/e2e_rep1.checkd_replay.count 2>/dev/null
cp $D/router_ctx.list $D/router_p3a_lines.txt $D/refs_census.out $D/recheck.out $E/certs/ 2>/dev/null
for c in $(cut -f1 $D/router_ctx.list); do case $c in */e2e_rep1/*) n=$(echo $c | sed 's#.*/e2e_rep1/\([^/]*\)/.*#\1#'); cp $c $E/certs/suite/e2e_$n.cert.json;; */acc_rep1/*) k=$(basename $(dirname $c)); n=$(grep -l "$k" $D/acc_rep1/o/*.key | head -1 | xargs basename | sed 's/.key$//'); cp $c $E/certs/1a/$n.cert.json;; esac; done
cp -r $D/covseeds $E/coverage/suite; cp -r $D/covseeds_1a $E/coverage/1a 2>/dev/null; cp $D/covseeds.out $D/covseeds_1a.out $D/covseeds_p3a.out $E/coverage/ 2>/dev/null
cp $D/p3a_seeds_regression.tsv $D/p3a_seeds_regression.out $D/p3a_seeds_regression.py $E/references/ 2>/dev/null; cp -r $D/refseeds $E/references/seeds; cp $D/refseeds.out $E/references/
cp $D/w134.out $D/w134/*.tsv $D/w134/*.cert.json $D/w134/*.refs.json $D/w134/dups.txt $E/w134/ 2>/dev/null
cp $D/brag.out $D/brag/* $E/brag/ 2>/dev/null; cp $D/w2.out $D/w2/* $E/w2/ 2>/dev/null
cp $D/qfx/results.txt $D/qfx/cases.json $D/qfx/*.out $D/qfx.out $E/fixtures/quantum/ 2>/dev/null; cp $D/qfx_off/results.txt $D/qfx_off/cases.json $D/qfx_off.out $E/fixtures/quantum_checks_disabled/ 2>/dev/null
cp $D/fx/results.txt $D/fx.out $E/fixtures/p2h/ 2>/dev/null; cp $D/fx/lookups.txt $E/fixtures/p2h/ 2>/dev/null
cp $D/sp.out $D/sp_eval.out $D/sp_eval.py $E/fixtures/partial_stream/ 2>/dev/null; for f in $D/sp/*.out $D/sp/stmts.txt $D/sp/deny_*.txt; do [ -f $f ] && cp $f $E/fixtures/partial_stream/; done
cp $D/flagsoff_same.log $D/flagsoff_maint.log $E/flagsoff/ 2>/dev/null; cp $D/tests/*.log $E/tests/ 2>/dev/null
cp $D/timing/table.md $D/timing/timing.tsv $D/timing.out $D/timing.list $E/timing/ 2>/dev/null
cp $D/indep.out $D/ckmod.out $E/independence/ 2>/dev/null; cp -r $D/indep $E/independence/indep 2>/dev/null
cp $D/env.sh $D/chain.sh $D/post.sh $D/collect.sh $D/e2e_run.sh $D/served_run.sh $D/acc_chain.sh $D/flagsoff.sh $D/pilot.sh $E/scripts/
du -sh $E
