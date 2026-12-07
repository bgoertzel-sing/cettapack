#!/bin/sh
# p2e: e2e through the P2E router on all suite stems, summ_p2e, p2e_served.py (and P2D's p2d_served.py on the same run, to
# isolate the counter change), e2e table. usage: served_run.sh OUT RUNS   (run under flock /tmp/cettapack-bench.lock)
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p2e; D=$P/scratch/p2e; O=$1; R=$2
export LD_LIBRARY_PATH=$P/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
export IMG=${IMG:-$D/img} TCC=${TCC:-$D/t_cc}
echo "# served_run $(date -u +%FT%TZ) head=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l) IMG=$IMG TCC=$TCC cetta=$(sha256sum $IMG/cetta | cut -c1-16) verify=${P2E_COLD_VERIFY:-bg}"
ST=${STEMS:-$(cat $D/e2e_stems.txt)}; sh $D/e2e_run.sh $O $R $ST
python3 $W/bench/sc1/accept/summ_p2e.py $O > $O.summ.out 2>&1; echo "summ rc=$?"
N=""; for s in $ST; do N="$N e2e_$s"; done
CETTA_DIAG_TMO=600 python3 $W/bench/sc-cov/p2e_served.py $O $IMG $P/scratch/p2c/s_on $P/scratch/p2c/cmp_on.tsv $P/scratch/p2b/ref $O.served.tsv $N > $O.served.out 2>&1; echo "served rc=$?"
CETTA_DIAG_TMO=600 python3 $W/bench/sc-cov/p2d_served.py $O $IMG $P/scratch/p2c/s_on $P/scratch/p2c/cmp_on.tsv $P/scratch/p2b/ref $O.served_p2dcounter.tsv $N > $O.served_p2dcounter.out 2>&1; echo "served(p2d counter) rc=$?"
python3 $W/bench/sc-cov/p2c_e2e_table.py $O.summ.out $O.served.tsv > $O.table.md 2>&1
head -1 $O.served.out; head -1 $O.served_p2dcounter.out; tail -2 $O.table.md
echo SERVED_RUN_DONE
