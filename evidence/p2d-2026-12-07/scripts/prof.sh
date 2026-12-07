#!/bin/sh
cd /home/openclaw/research-agent/projects/cettapack/scratch/p2d/img; export LD_LIBRARY_PATH=/home/openclaw/research-agent/projects/cettapack/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux

for v in "$@"; do t=""; for i in 1 2 3; do s=$(date +%s%N); CETTA_PETTA_SEARCH_MACHINE=1 timeout 300 ./cetta --lang petta --profile extended --space-engine native examples/$v.metta > /tmp/prof_$v.out 2>&1; rc=$?; t="$t $(( ($(date +%s%N)-s)/1000000 ))"; done; echo "$v rc=$rc ms:$t lines=$(wc -l < /tmp/prof_$v.out)"; done
