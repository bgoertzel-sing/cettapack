# p2f w4 (s1_w4). One w4 chainer run is ~20 min on pop-os, so not every edit gets both arms, and after the base two streams
# run in parallel on two images (each stream one edit at a time; up to 4 w4 cetta processes at once on 8 cores).
#   stream A, w4/ (default guard), image img_ed: base; covered deletes: fact_rm 9 (p2e + p2f arms), fact_rm 10, rule_rm 16,
#             rule_rm 17 (p2f arm)
#   stream B, w4_raw/ (P2F_GUARD=none: fe_check trusted as is; base copied from w4/), image img_w4b: tv 0 (p2e + p2f),
#             query_add 19 (p2f), tv 1 (p2f)
# The base run itself is a P2E cold path on the unedited w4 (no lineage yet): a third capture-path sample.
# TMO raised to 3600 s (the w4 capture is longer than the default 1200 s).
. /home/openclaw/research-agent/projects/cettapack/scratch/p2f/env.sh
export TMO=3600
rm -rf $D/img_w4b; cp -a $D/img_ed $D/img_w4b
IMG=$D/img_ed ARMS="p2f" sh $A/p2f_edits.sh $D/w4 s1_w4 > $D/w4_base.log 2>&1   # base only (no ids)
( IMG=$D/img_ed ARMS="p2e p2f" sh $A/p2f_edits.sh $D/w4 s1_w4 9
  IMG=$D/img_ed ARMS="p2f" sh $A/p2f_edits.sh $D/w4 s1_w4 10 16 17 ) > $D/w4_A.log 2>&1 &
( mkdir -p $D/w4_raw; [ -d $D/w4_raw/base ] || cp -a $D/w4/base $D/w4_raw/base
  P2F_GUARD=none IMG=$D/img_w4b ARMS="p2e p2f" sh $A/p2f_edits.sh $D/w4_raw s1_w4 0
  P2F_GUARD=none IMG=$D/img_w4b ARMS="p2f" sh $A/p2f_edits.sh $D/w4_raw s1_w4 19 1 ) > $D/w4_B.log 2>&1 &
wait
echo W4_DONE
