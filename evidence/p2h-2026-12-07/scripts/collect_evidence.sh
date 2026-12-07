#!/bin/sh
# p2h: copy summaries, tables, key log lines and small files into evidence/p2h-2026-12-07 (no program text, no printed outputs).
. /home/openclaw/research-agent/projects/cettapack/scratch/p2h/env.sh
E=$W/evidence/p2h-2026-12-07; mkdir -p $E/acceptance $E/fixtures $E/census $E/overhead $E/flagsoff $E/tests $E/lineage $E/logs $E/scripts $E/unit
for t in rep1 rep2; do [ -d $D/e2e_$t ] || continue
  for f in log summ.out served.out served.tsv table.md; do [ -f $D/e2e_$t.$f ] && cp $D/e2e_$t.$f $E/acceptance/e2e_$t.$f; done
  grep -h "^COLD \|^FINAL \|^GATE \|^PROBE \|^COSTDEC \|^KEEP \|^P2H_\|^VERIFY \|^PENDINGPROBE \|^EXPORTCMP \|^GENINC_IDENTITY \|^PUTREPLAY \|VIOLATION\|^P2H_VERIFY\|^# accept" $D/e2e_$t/log.txt > $E/acceptance/e2e_$t.keylines.txt
  cat $D/e2e_$t/o/*.r*.sig 2>/dev/null | awk '{print $1, $(NF-1), $NF}' | sort | uniq -c | sort -rn | head -30 > $E/acceptance/e2e_$t.lookup_status.txt; done
for t in acc_rep1; do [ -d $D/$t ] || continue
  for f in accept.out summ.out fb.out tveq.out proof.out; do [ -f $D/$t.$f ] && cp $D/$t.$f $E/acceptance/$t.$f; done; cp $D/${t}_chain.log $E/acceptance/
  grep -h "^COLD \|^FINAL \|^GATE \|^KEEP \|^P2H_\|^VERIFY \|^PENDINGPROBE \|^GENINC_IDENTITY \|VIOLATION\|^P2H_VERIFY\|^# accept" $D/$t/log.txt > $E/acceptance/$t.keylines.txt; done
for t in fx1 fx2; do [ -d $D/$t ] || continue; mkdir -p $E/fixtures/$t; cp $D/$t/results.txt $D/$t/lookups.txt $E/fixtures/$t/ 2>/dev/null
  cp $D/$t/router1.key.txt $D/$t/router2.key.txt $E/fixtures/$t/ 2>/dev/null
  for x in $D/img_fx/examples/acc_fx_*.closedq.log $D/img_fx/examples/acc_fx_*.openq.log; do [ -f $x ] && cp $x $E/fixtures/$t/ 2>/dev/null; done
  (cd $D/$t/o && for f in *.out; do echo "$(sha256sum < $f | cut -c1-16) $(wc -l < $f) $f"; done) > $E/fixtures/$t/outputs_sha_lines.txt 2>/dev/null
  grep -h "^(capqc 0 " $D/$t/o/fx_dir_*.cap.out 2>/dev/null | cut -c1-14 > $E/fixtures/$t/capqc0_heads.txt; done
for f in census_rep2.out census_rep2.tsv census_fx2.out census_fx2.tsv; do [ -f $D/$f ] && cp $D/$f $E/census/; done
[ -d $D/overhead_rep2 ] && cp $D/overhead_rep2/overhead.md $D/overhead_rep2/overhead.tsv $D/overhead_rep2.out $E/overhead/ 2>/dev/null
[ -f $D/w4/w4_cost.txt ] && cp $D/w4/w4_cost.txt $E/overhead/
for m in same maint; do [ -f $D/flagsoff_${m}_rep1.log ] && cp $D/flagsoff_${m}_rep1.log $E/flagsoff/; done
[ -d $D/tests_rep1 ] && cp $D/tests_rep1/* $E/tests/
if [ -d $D/lin_rep2 ]; then cp $D/lin_rep2/run.log $D/lin_rep2/gen.tsv $E/lineage/ 2>/dev/null; for v in $D/lin_rep2/v*; do [ -f $v/log.txt ] && grep -h "^COLD \|^FINAL \|^GATE \|P2H\|^VERIFY \|^LINEAGE\|^PUTREPLAY \|^REBUILD " $v/log.txt > $E/lineage/$(basename $v).keylines.txt; done; fi
cp $D/chain_rep1.log $D/chain2.log $D/phase2_rep2.log $D/pilot1.log $E/logs/ 2>/dev/null
cp $D/chain.sh $D/chain2.sh $D/phase2.sh $D/acc_chain.sh $D/flagsoff.sh $D/served_run.sh $D/e2e_run.sh $D/env.sh $D/collect_evidence.sh $E/scripts/ 2>/dev/null
echo COLLECTED
