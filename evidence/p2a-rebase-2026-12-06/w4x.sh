#!/bin/sh
D=/home/openclaw/research-agent/projects/cettapack/scratch/p2a-rebase; f=$D/img/examples/s1_w4.metta; mkdir -p $D/w4x
t0=$(date +%s)
for v in ff m; do (PYTHONHASHSEED=0 python3 $D/src_$v/bench/s1/kernel/export_kb3.py $f $D/w4x/w4.$v.map > $D/w4x/w4.$v.dag 2> $D/w4x/w4.$v.err; echo "$v rc=$?" >> $D/w4x/rc.txt) & done; wait
s=SAME; for x in dag map err; do cmp -s $D/w4x/w4.ff.$x $D/w4x/w4.m.$x || s="DIFF($x)"; done
echo "s1_w4 (sha $(sha256sum $f | cut -c1-16)) ff7f692 vs merged export: $s dag_bytes=$(wc -c < $D/w4x/w4.m.dag) dag_sha=$(sha256sum < $D/w4x/w4.m.dag | cut -c1-16) sec=$(( $(date +%s)-t0 )) $(tr '\n' ' ' < $D/w4x/rc.txt)" > $D/w4x/result.txt

