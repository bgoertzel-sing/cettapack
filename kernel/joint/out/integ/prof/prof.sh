#!/bin/sh
# step profile of the routed CeTTa run (lures_m_s1): p0 empty | p1 janus+tier import | p2b +pending facts | p2 +tier calls w/o asks | p3 full
cd /hive/protomega2/work/tmp/scp1/img2
for i in 1 2 3 4 5; do for p in p0 p1 p2b p2 p3; do
  s=$(date +%s%N); env -u PYTHONPATH LD_LIBRARY_PATH=/hive/protomega2/work/toolchain/env/lib:/hive/protomega2/work/tmp/integ/janus_t/pylib PYTHONHOME=/hive/protomega2/work/toolchain/masterenv timeout 60 ./cetta --lang petta --profile extended --space-engine native /hive/protomega2/work/tmp/integ/prof/$p.metta > /hive/protomega2/work/tmp/integ/prof/$p.out 2>&1
  echo "$p $i rc=$? ms=$(( ($(date +%s%N)-s)/1000000 )) load=$(cut -d' ' -f1 /proc/loadavg)"; done; done
echo PROF_DONE
