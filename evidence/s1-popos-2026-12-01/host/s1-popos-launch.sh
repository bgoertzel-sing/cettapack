#!/bin/bash
cd /home/openclaw/research-agent/projects/cettapack/wt/s1-popos
S=/home/openclaw/research-agent/projects/cettapack/scratch
RUNS=5 bash bench/s1/run_s1_popos.sh $S/s1-popos-run > $S/s1-popos-run.console 2>&1 &
P=$!
echo $P > $S/s1-popos-run.pid
: > $S/s1-popos-load.txt
while kill -0 $P 2>/dev/null; do
  echo "$(date -u +%FT%TZ) load=$(cut -d' ' -f1-3 /proc/loadavg) top=$(ps -eo pcpu,comm --sort=-pcpu --no-headers | head -4 | awk '{printf "%s:%s,", $2, $1}')" >> $S/s1-popos-load.txt
  sleep 30
done
wait $P; echo "exit=$?" > $S/s1-popos-run.exit
