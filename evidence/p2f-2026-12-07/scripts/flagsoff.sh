# p2f flags off: accept_p2f.sh with P2F_EDIT unset against accept_p2e.sh (cold path only), same image, 4 1a programs.
# Compares the files each run leaves (replay, route, skel, load, closedq/openq/writeq logs, cold.out printed output) and the
# COLD line's key=value fields both write. Image: img_ed (no edits pending: the edit harness restores W.metta).
. /home/openclaw/research-agent/projects/cettapack/scratch/p2f/env.sh
X=$D/img_ed/examples; O=$D/flagsoff; rm -rf $O; mkdir -p $O
for n in direct smokes machine_failure_inversion toothbrush; do
  cmp -s $X/$n.metta $D/img_acc/examples/$n.metta 2>/dev/null || cmp -s $X/$n.metta $X/$n.metta.orig || { echo "SKIP $n: not the original program"; continue; }
  for t in p2e p2f; do
    if [ $t = p2e ]; then IMG=$D/img_ed P2E_COLD_ONLY=1 sh $A/accept_p2e.sh $O/$t.$n $n > $O/$t.$n.out 2>&1
    else env -u P2F_EDIT IMG=$D/img_ed P2E_COLD_ONLY=1 sh $A/accept_p2f.sh $O/$t.$n $n > $O/$t.$n.out 2>&1; fi
    mkdir -p $O/$t.$n/x; for f in $X/acc_$n.replay.metta $X/acc_$n.route.metta $X/acc_$n.skel.metta $X/acc_$n.load.metta $X/acc_$n.*.log; do [ -f $f ] && cp $f $O/$t.$n/x/; done
  done
  d=SAME; for f in $O/p2e.$n/x/*; do cmp -s $f $O/p2f.$n/x/$(basename $f) || d="DIFF:$(basename $f)"; done
  cmp -s $O/p2e.$n/o/$n.cold.out $O/p2f.$n/o/$n.cold.out || d="$d DIFF:cold.out"
  ls $O/p2f.$n/ccache/p2f 2>/dev/null | grep -q . && d="$d LINEAGE_WRITTEN"
  echo "FLAGSOFF $n files=$(ls $O/p2e.$n/x | wc -l) $d"
done
echo FLAGSOFF_DONE
