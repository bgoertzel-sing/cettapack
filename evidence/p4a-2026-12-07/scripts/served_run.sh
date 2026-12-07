#!/bin/sh
# p4a (t-2026-12-07-cettapack-sc-p4a-w2-intervals): a copy of P3B's script with the paths of this task (wt/p4a, scratch/p4a, t_cc of this tree, main 33f6af8)
# p3a (from P2H): e2e on all suite stems, summ_p2e, p2e_served.py, e2e table. usage: served_run.sh OUT RUNS (under flock /tmp/cettapack-bench.lock)
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p4a; D=$P/scratch/p4a; O=$1; R=$2
export LD_LIBRARY_PATH=$P/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
export P2G_GENINC_CHECK=1 IMG=${IMG:-$D/img_s} TCC=${TCC:-$D/bin/t_cc} P3A_TCERT=${P3A_TCERT:-$P/scratch/p3b/t_cert}
echo "# served_run $(date -u +%FT%TZ) head=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l) IMG=$IMG TCC=$TCC cetta=$(sha256sum $IMG/cetta | cut -c1-16) tcc=$(sha256sum $TCC | cut -c1-16) tcert=$(sha256sum $P3A_TCERT | cut -c1-16) verify=${P2E_COLD_VERIFY:-bg} p2f=${P2F_EDIT:-1} p2h=${P2H_CONTRACT:-1} p3a=${P3A_CERT:-1} p3b_checkd=${P3B_CHECKD:-1} load=$(cut -d' ' -f1-3 /proc/loadavg)"
ST=${STEMS:-$(cat $P/scratch/p2h/e2e_stems.txt)}; sh $D/e2e_run.sh $O $R $ST
python3 $W/bench/sc1/accept/summ_p2e.py $O > $O.summ.out 2>&1; echo "summ rc=$?"
N=""; for s in $ST; do N="$N e2e_$s"; done
CETTA_DIAG_TMO=600 python3 $W/bench/sc-cov/p2e_served.py $O $IMG $P/scratch/p2c/s_on $P/scratch/p2c/cmp_on.tsv $P/scratch/p2b/ref $O.served.tsv $N > $O.served.out 2>&1; echo "served rc=$?"
python3 $W/bench/sc-cov/p2c_e2e_table.py $O.summ.out $O.served.tsv > $O.table.md 2>&1
head -1 $O.served.out; tail -2 $O.table.md
echo SERVED_RUN_DONE
