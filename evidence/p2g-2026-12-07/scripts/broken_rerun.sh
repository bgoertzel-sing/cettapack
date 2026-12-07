#!/bin/sh
# p2g: rerun the broken-program edits of the lineage chains (cold path only, p2e and p2g arms from the chain's base state) with
# the final router (rebuild accepts a failing program's capture when its exit status equals the plain run's and its expansion
# equals the plain output byte for byte). Writes chains/W/bI.{p2e,p2g}/ in place of the first run's (moved to bI.*.run1).
. /home/openclaw/research-agent/projects/cettapack/scratch/p2g/env.sh
export IMG=$D/img_ed; X=$D/img_ed/examples
for w in stationops_fold_inverse direct smokes toothbrush machine_failure_inversion raveninduction raveninduction_implication_pettachainer deductionrevision flyingraven; do
  C=$D/chains/$w; [ -d $C/base.state ] || continue
  for i in $(grep -o 'broken b[0-9]* p2g' $C/run.log | awk '{print substr($2,2)}'); do
    python3 $A/p2g_editgen.py make $C/orig.metta $X/$w.metta $i; touch $X/$w.metta
    for a in p2e p2g; do [ -d $C/b$i.$a ] && [ ! -d $C/b$i.$a.run1 ] && mv $C/b$i.$a $C/b$i.$a.run1
      O=$C/b$i.$a.state; rm -rf $O; cp -a $C/base.state $O; rm -f $O/log.txt
      if [ $a = p2e ]; then P2E_COLD_ONLY=1 sh $A/accept_p2e.sh $O $w > $C/b$i.$a.out 2>&1; rc=$?
      else P2F_EDIT=1 P2E_COLD_ONLY=1 sh $A/accept_p2f.sh $O $w > $C/b$i.$a.out 2>&1; rc=$?; fi
      mkdir -p $C/b$i.$a/o; mv $O/log.txt $C/b$i.$a/log.txt; for f in $O/o/$w.*; do [ -f $f ] && [ $(stat -c %s $f) -le 2000000 ] && cp $f $C/b$i.$a/o/; done; rm -rf $O
      echo "$(date -u +%T) rerun broken b$i $a rc=$rc $(grep '^COLD ' $C/b$i.$a/log.txt | grep -o 'p2f=[^ ]*\|cold_wall_ms=[0-9]*\|verify_state=[A-Z]*\|p2g_rebuild=[^ ]*\|p2g_put_src=[^ ]*' | tr '\n' ' ')" | tee -a $C/run.log
    done
  done
  cp $C/orig.metta $X/$w.metta
done
echo BROKEN_RERUN_DONE
