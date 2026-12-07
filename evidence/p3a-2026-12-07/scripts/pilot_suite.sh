#!/bin/sh
# pilot: emit + replay over every pack of a suite run dir. usage: pilot_suite.sh RUN_DIR IMG OUTDIR
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p3a; D=$P/scratch/p3a; RUN=$1; IMG=$2; O=$3; mkdir -p $O; X=$IMG/examples
REG=$W/bench/sc1/contracts/registry.txt; TV=$IMG/tv_formulas.metta
for d in $RUN/*/; do s=$(basename $d); n=e2e_$s; K=$(ls -d $d/ccache/*-*/ 2>/dev/null | grep -v dropped | head -1); [ -n "$K" ] || { echo "$s NOPACK"; continue; }
  cap=$d/o/$n.capture.out
  e=$(python3 $W/bench/sc1/cert/p3a_emit.py --tcert $D/t_cert --registry $REG --tvlib $TV --entry $K --program $X/$n.metta --replay $X/acc_$n.replay.metta --capture $cap --qprefix $X/acc_$n --name $n --out $O/$n.cert.json 2>&1 | tail -1)
  r=$(python3 $W/bench/sc1/cert/p3a_replay.py $O/$n.cert.json --entry $K --registry $REG --tvlib $TV 2>&1 | tail -1)
  echo "$s | $e | $r"; done