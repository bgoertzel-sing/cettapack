#!/bin/sh
# p2g item 4: w4 first answer with gen_lazy.py (P2G_GENINC=0) against gen_lazy_inc.py (P2G_GENINC=1), same version (the w4 lineage's
# v1 text, form 20582 deleted), each from a copy of the lineage's base state (v0 verified, lineage + gen memo of v0), cold path
# only, P2G_REBUILD=0 (the rebuild does not touch the answer path; skipped to save 30 min of background CPU). The two arms run at
# the same time on two images (img_w4, img_w4b) so that both see the same load. Untimed afterwards: identity of the two arms'
# gen outputs (p2g_geninc_cmp.py).
. /home/openclaw/research-agent/projects/cettapack/scratch/p2g/env.sh
O=$D/w4_geninc; rm -rf $O; mkdir -p $O; C=$D/chains_w4/s1_w4
[ -d $D/img_w4b ] || cp -a $D/img_w4 $D/img_w4b
for g in 0 1; do I=$D/img_w4; [ $g = 1 ] && I=$D/img_w4b
  cp $C/v1.src.metta $I/examples/s1_w4.metta; touch $I/examples/s1_w4.metta
  rm -rf $O/gi$g; cp -a $C/base.state $O/gi$g; rm -f $O/gi$g/log.txt
  ( env IMG=$I TMO=3600 P2F_EDIT=1 P2G_GENINC=$g P2G_REBUILD=0 P2E_COLD_ONLY=1 sh $A/accept_p2f.sh $O/gi$g s1_w4 > $O/gi$g.out 2>&1; echo "gi$g rc=$?" >> $O/done.txt ) &
done
wait
python3 $A/p2g_geninc_cmp.py $D/img_w4/examples/acc_s1_w4 $D/img_w4b/examples/acc_s1_w4 > $O/cmp.txt 2>&1
for g in 0 1; do grep '^COLD ' $O/gi$g/log.txt | tr ' ' '\n' | grep -E '^(p2f|gen_ms|gen_inc|synth_ms|answer_run_ms|key_miss_ms|mkreplay_ms|cold_wall_ms|verify_state)=' | tr '\n' ' '; echo " (gi$g)"; done > $O/summary.txt
cp $D/img_w4/examples/s1_w4.metta.orig $D/img_w4/examples/s1_w4.metta; cp $D/img_w4b/examples/s1_w4.metta.orig $D/img_w4b/examples/s1_w4.metta
echo W4_GENINC_DONE >> $O/done.txt
