#!/bin/sh
# p2c: e2e through the live 1a router on all suite stems, then p2c_served.py (served-vs-kernel-exact by gap).
# usage: served_run.sh OUT RUNS   (run under flock /tmp/cettapack-bench.lock)
P=/home/openclaw/research-agent/projects/cettapack; W=${W:-$P/wt/p2c}; D=$P/scratch/p2c; O=$1; R=$2
export LD_LIBRARY_PATH=$P/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
echo "# served_run $(date -u +%FT%TZ) head=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l) IMG=${IMG:-$D/img} TCC=${TCC:-$D/t_cc_p2b} cetta=$(sha256sum ${IMG:-$D/img}/cetta | cut -c1-16)"
ST=${STEMS:-$(cat $D/e2e_stems.txt)}; sh $D/e2e_run.sh $O $R $ST
N=""; for s in $ST; do N="$N e2e_$s"; done
CETTA_DIAG_TMO=600 python3 $W/bench/sc-cov/p2c_served.py $O ${IMG:-$D/img} $D/s_on $D/cmp_on.tsv $P/scratch/p2b/ref $O.served.tsv $N > $O.served.out 2>&1; echo "served rc=$?"
cat $O.served.out
echo SERVED_RUN_DONE
