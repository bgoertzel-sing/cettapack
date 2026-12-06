#!/bin/sh
# review-1 F5: the flag-off byte check of cmp_acc.sh without the v3.2 run directory. The reference is committed:
# evidence/integ-review1/v32_acc_out.sha256 (sha256 of every v3.2 acceptance output) and v32_acc_decisions.txt
# (the router's GATE/KEEP lines). usage: cmp_acc_sha.sh NEW_OUT   (NEW_OUT = an accept.sh outdir, JSG unset)
N=${1:?new acceptance outdir}; H=$(cd $(dirname $0) && pwd); E=$(cd $H/../../.. && pwd)/evidence/integ-review1
same=0; diff=0; miss=0
while read sha b; do case $b in *.cexp.out|empty.out|*.proto2.out) continue;; esac
  if [ ! -f $N/o/$b ]; then miss=$((miss+1)); echo "MISSING $b"
  elif [ "$(sha256sum < $N/o/$b | cut -c1-64)" = "$sha" ]; then same=$((same+1)); else diff=$((diff+1)); echo "DIFF $b"; fi
done < $E/v32_acc_out.sha256
grep -h "^GATE\|^KEEP" $N/log.txt | cmp -s - $E/v32_acc_decisions.txt && dec=SAME || dec=DIFFERENT
echo "outputs identical=$same differ=$diff missing=$miss; GATE/KEEP decisions $dec"
