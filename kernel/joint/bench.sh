#!/bin/sh
# Speed bench for kernel/joint (acceptance 3/4).  Usage: bench.sh MODELDIR [runs]
# MODELDIR holds text models (jsg.py to_text): device_M1000.txt (private spec),
# explaining_away_l_s{1,2}.txt, treewidth_w10_s{1,2}.txt (suite_bridge.py).
# Prints load1 before/after and one JSON line per model.  Refuses when load1 > 8.
D=${1:?model dir}; R=${2:-15}; B=$(dirname "$0")/build/jsg_bench
l=$(cut -d' ' -f1 /proc/loadavg); echo "load_before $l"
if [ "$(echo "$l > 8" | bc 2>/dev/null || awk -v l="$l" 'BEGIN{print (l>8)}')" = 1 ]; then echo "REFUSED: load1 $l > 8"; exit 3; fi
for x in "device_M1000 998" "device_M100 98" "explaining_away_l_s1 0" "explaining_away_l_s2 0" "treewidth_w10_s1 0" "treewidth_w10_s2 0"; do
  set -- $x
  [ -f "$D/$1.txt" ] || { echo "skip $1"; continue; }
  "$B" "$D/$1.txt" "$R" "$2" | sed "s#$D/##"
done
echo "load_after $(cut -d' ' -f1 /proc/loadavg)"
