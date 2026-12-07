# p2f: guarded rerun of the one covered edit the guard refuses that chain2's sets2 list missed (stationops_fold_inverse e0, tv).
. /home/openclaw/research-agent/projects/cettapack/scratch/p2f/env.sh
w=stationops_fold_inverse; mkdir -p $D/sets2/$w; [ -d $D/sets2/$w/base ] || cp -a $D/sets1/$w/base $D/sets2/$w/base
IMG=$D/img_ed ARMS=p2f sh $A/p2f_edits.sh $D/sets2/$w $w 0 > $D/sets2b.out 2>&1; echo "sets2b $w rc=$?"
[ -e $D/sets2/$w/e0.p2e ] || ln -s $D/sets1/$w/e0.p2e $D/sets2/$w/e0.p2e
echo SETS2B_DONE
