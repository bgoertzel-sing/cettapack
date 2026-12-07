#!/bin/sh
# p2g item 4, second w4 gen_lazy off/on pair: as w4_geninc.sh, but the arms run one after the other (gen_lazy.py first), each
# alone on the host apart from its own background verification, on img_w4. P2G_REBUILD=0.
. /home/openclaw/research-agent/projects/cettapack/scratch/p2g/env.sh
O=$D/w4_geninc2; rm -rf $O; mkdir -p $O; C=$D/chains_w4/s1_w4; I=$D/img_w4
for g in 0 1; do
  cp $C/v1.src.metta $I/examples/s1_w4.metta; touch $I/examples/s1_w4.metta
  rm -rf $O/gi$g; cp -a $C/base.state $O/gi$g; rm -f $O/gi$g/log.txt
  env IMG=$I TMO=3600 P2F_EDIT=1 P2G_GENINC=$g P2G_REBUILD=0 P2E_COLD_ONLY=1 sh $A/accept_p2f.sh $O/gi$g s1_w4 > $O/gi$g.out 2>&1; echo "gi$g rc=$? $(cut -d' ' -f1-3 /proc/loadavg)" >> $O/done.txt
done
for g in 0 1; do grep '^COLD ' $O/gi$g/log.txt | tr ' ' '\n' | grep -E '^(p2f|gen_ms|gen_inc|synth_ms|answer_run_ms|key_miss_ms|mkreplay_ms|proofs_ms|fe_ms|cold_wall_ms|fg_cpu_ms|verify_state)=' | tr '\n' ' '; echo " (gi$g)"; done > $O/summary.txt
cp $I/examples/s1_w4.metta.orig $I/examples/s1_w4.metta
echo W4_GENINC2_DONE >> $O/done.txt
