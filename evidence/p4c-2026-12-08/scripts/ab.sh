#!/bin/sh
# p4c: is the cost gate's KEEP on explicit_exists / negated_evidence_merge caused by hash-consing? A/B on those two suite
# files: hash-consing off (K3_HASHCONS=0, main's export) and on, alternating order, 2 pairs, RUNS=3 each, under the
# bench lock, after rep2. The COSTDEC lines (the router's own cost-gate measurements) are the comparison.
. /home/openclaw/research-agent/projects/cettapack/scratch/p4c/env.sh
L=$D/chain.log; LK=/tmp/cettapack-bench.lock; O=$D/ab; mkdir -p $O
while ! grep -q REP2_DONE $L; do sleep 30; done
echo "ab start $(date -u +%T) load=$(cut -d' ' -f1-3 /proc/loadavg)" >> $L
for i in 1 2; do if [ $i = 1 ]; then ORD="0 1"; else ORD="1 0"; fi
  for hc in $ORD; do rm -f $D/img_s/examples/acc_*
    flock $LK env K3_HASHCONS=$hc sh $D/e2e_run.sh $O/hc$hc.$i 3 explicit_exists negated_evidence_merge > $O/hc$hc.$i.log 2>&1
    for s in explicit_exists negated_evidence_merge; do echo "AB pair=$i hashcons=$hc $s $(grep -h "COSTDEC e2e_$s" $O/hc$hc.$i/$s/log.txt | tail -1 | cut -d' ' -f3-)"; done >> $O/ab.txt
  done; done
echo "ab done $(date -u +%T)" >> $L; echo AB_DONE >> $L
