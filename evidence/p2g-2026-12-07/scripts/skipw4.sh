# kills run_all.sh's own w4 step as soon as it starts (w4 runs separately: w4_run.sh -> chains_w4/)
D=/home/openclaw/research-agent/projects/cettapack/scratch/p2g
while :; do
  if grep -q RUN_ALL_DONE $D/run_all.log 2>/dev/null; then exit 0; fi
  P=$(ps -eo pid,args | grep 'chains/s1_w4 s1_w4' | grep -v grep | awk '{print $1}')
  if [ -n "$P" ]; then for i in 1 2 3 4 5; do P=$(ps -eo pid,args | grep -E 'chains/s1_w4|img_ed/examples/(acc_)?s1_w4' | grep -v grep | awk '{print $1}'); [ -z "$P" ] && break; kill $P 2>/dev/null; sleep 1; done
    cp $D/img_ed/examples/s1_w4.metta.orig $D/img_ed/examples/s1_w4.metta; echo "$(date -u +%T) w4 step of run_all skipped by skipw4.sh (w4 ran as w4_run.sh in chains_w4/)" >> $D/run_all.log; exit 0; fi
  sleep 1
done
