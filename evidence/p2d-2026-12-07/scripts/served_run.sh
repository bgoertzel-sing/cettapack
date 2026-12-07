#!/bin/sh
# p2d: e2e through the P2D router on all suite stems, summ_p2d, then p2d_served.py (served-vs-kernel-exact by gap) and the e2e table.
# usage: served_run.sh OUT RUNS   (run under flock /tmp/cettapack-bench.lock)
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p2d; D=$P/scratch/p2d; O=$1; R=$2
export LD_LIBRARY_PATH=$P/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
export IMG=${IMG:-$D/img} TCC=${TCC:-$D/t_cc}
echo "# served_run $(date -u +%FT%TZ) head=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l) IMG=$IMG TCC=$TCC cetta=$(sha256sum $IMG/cetta | cut -c1-16)"
ST=${STEMS:-$(cat $D/e2e_stems.txt)}; sh $D/e2e_run.sh $O $R $ST
python3 $W/bench/sc1/accept/summ_p2d.py $O > $O.summ.out 2>&1; echo "summ rc=$?"
N=""; for s in $ST; do N="$N e2e_$s"; done
CETTA_DIAG_TMO=600 python3 $W/bench/sc-cov/p2d_served.py $O $IMG $P/scratch/p2c/s_on $P/scratch/p2c/cmp_on.tsv $P/scratch/p2b/ref $O.served.tsv $N > $O.served.out 2>&1; echo "served rc=$?"
python3 $W/bench/sc-cov/p2c_e2e_table.py $O.summ.out $O.served.tsv > $O.table.md 2>&1
cat $O.served.out; tail -2 $O.table.md
echo SERVED_RUN_DONE
