#!/bin/sh
# summ.py, fb_gate.sh, run_tveq.sh, proof_check.py, sequentially (one heavy run at a time). Waits while load1 > 8.
A=/hive/protomega2/work/p2a-wt/bench/sc1/accept; P=/hive/protomega2/work/tmp/p2a; O=$P/acc4; N=$(cat $P/acc_names.txt)
while [ $(cut -d. -f1 /proc/loadavg) -ge 8 ]; do sleep 30; done
echo "start $(date -u +%T) load=$(cut -d' ' -f1 /proc/loadavg)" > $P/acc4_chain.log
RUNS=3 sh $A/accept.sh $O $N > $O.accept.out 2>&1; echo "accept rc=$? $(date -u +%T)" >> $P/acc4_chain.log
python3 $A/summ.py $O > $O.summ.out 2>&1; echo "summ rc=$?" >> $P/acc4_chain.log
sh $A/fb_gate.sh $O $N > $O.fb.out 2>&1; echo "fb rc=$? $(date -u +%T)" >> $P/acc4_chain.log
sh $A/run_tveq.sh $O $N > $O.tveq.out 2>&1; echo "tveq rc=$? $(date -u +%T)" >> $P/acc4_chain.log
python3 $A/proof_check.py $O $N > $O.proof.out 2>&1; echo "proof rc=$? $(date -u +%T)" >> $P/acc4_chain.log
echo ACC_CHAIN_DONE >> $P/acc4_chain.log
