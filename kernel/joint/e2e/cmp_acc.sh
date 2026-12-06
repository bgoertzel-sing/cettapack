#!/bin/sh
# flag-off check: every program output of a 1a acceptance run (accept.sh, JSG unset) vs the v3.2 reference run, byte for byte;
# plus the router's per-file decisions (GATE / KEEP lines). usage: cmp_acc.sh NEW_OUT REF_OUT
N=$1; R=$2; same=0; diff=0; miss=0
for f in $R/o/*.out; do b=$(basename $f); case $b in *.cexp.out|empty.out|*.proto2.out) continue;; esac
  if [ ! -f $N/o/$b ]; then miss=$((miss+1)); echo "MISSING $b"; elif cmp -s $f $N/o/$b; then same=$((same+1)); else diff=$((diff+1)); echo "DIFF $b"; fi; done
grep -h "^GATE\|^KEEP" $R/log.txt > /tmp/.r.$$ 2>/dev/null; grep -h "^GATE\|^KEEP" $N/log.txt > /tmp/.n.$$
cmp -s /tmp/.r.$$ /tmp/.n.$$ && dec=SAME || dec=DIFFERENT; rm -f /tmp/.r.$$ /tmp/.n.$$
echo "outputs identical=$same differ=$diff missing=$miss; GATE/KEEP decisions $dec"
