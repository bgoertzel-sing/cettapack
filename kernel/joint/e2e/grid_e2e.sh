#!/bin/sh
# jsg-integrate e2e grid: for each game, routed CeTTa run (run_e2e.sh, REPS reps) then native master (run_master.sh), load-gated.
#   grid_e2e.sh OUTDIR MASTERDIR "fam:size ..." SEEDS [REPS]
set -u
O=$1; M=$2; GAMES=$3; SEEDS=$4; REPS=${5:-3}
E=$(cd "$(dirname "$0")" && pwd); RM=${RUN_MASTER:-/hive/protomega2/work/tmp/integ/run_master.sh}
gate() { while [ "$(cut -d' ' -f1 /proc/loadavg | cut -d. -f1)" -ge 8 ]; do sleep 20; done; }
mkdir -p $O $M
for g in $GAMES; do f=${g%%:*}; s=${g##*:}; for n in $SEEDS; do
  gate; echo "$(date +%T) e2e $f $s $n" >> $O/grid.log; $E/run_e2e.sh $f $s $n $O $REPS >> $O/grid.log 2>&1
  if [ ! -f $M/${f}_${s}_s$n.err ]; then
    gate; t=$(date +%s); sh $RM $f $s $n $M/${f}_${s}_s$n; echo "wall_s=$(( $(date +%s)-t ))" >> $M/${f}_${s}_s$n.err
    echo "$(date +%T) master $f $s $n done" >> $O/grid.log
  fi
done; done
echo "$(date +%T) GRID DONE" >> $O/grid.log
