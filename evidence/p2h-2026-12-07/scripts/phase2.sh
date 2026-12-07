#!/bin/sh
# p2h phase 2 (after chain.sh): overhead table (suite programs), w4 cold build + verify cost, a P2F lineage with P2H on
# (existential_residual, 2 covered deletions), census over every pack the runs produced. Timed steps under the bench lock.
. /home/openclaw/research-agent/projects/cettapack/scratch/p2h/env.sh; export FE_CHECK=$D/fe_check
TAG=${1:-rep1}; L=$D/phase2_$TAG.log; echo "phase2 start $(date -u +%FT%TZ) head=$(git -C $W rev-parse --short HEAD) load=$(cut -d' ' -f1-3 /proc/loadavg)" > $L
C=$W/bench/sc1/contracts
PROGS=$(for s in $(cat $D/e2e_stems.txt); do echo $D/img/examples/e2e_$s.metta; done)
flock /tmp/cettapack-bench.lock env CAPDIR=$D/e2e_$TAG/o python3 $C/p2h_overhead.py $D/overhead_$TAG $D/t_cc $D/img $C/registry.txt $D/img/examples $PROGS > $D/overhead_$TAG.out 2>&1; echo "overhead rc=$? $(date -u +%T)" >> $L
# w4: cold build with/without the declaration (C export of 39919 forms) and the background verification, 3 reps each
mkdir -p $D/w4; cp $P/scratch/p2g/img_w4/examples/s1_w4.metta $D/w4/s1_w4.metta
flock /tmp/cettapack-bench.lock sh -c '
K="--kernel '$D'/img/cetta --chainer '$D'/img --tvlib '$D'/img/tv_formulas.metta --deny '$D'/w4/deny.txt"; cat '$W'/bench/s2/inproc/search_dep.txt '$W'/bench/s2/inproc/search_dep_s2.txt > '$D'/w4/deny.txt
for i in 1 2 3; do for arm in 0 1; do rm -rf '$D'/w4/c$arm; X=""; [ $arm = 1 ] && X="--decl '$C'/registry.txt --require ordered-stream --use closed"
  s=$(date +%s%N); r=$('$D'/t_cc cc '$D'/w4/s1_w4.metta '$D'/w4/c$arm $K $X --memo '$D'/w4/memo); e=$(( ($(date +%s%N)-s)/1000 )); echo "W4B arm=$arm us=$e $r" | cut -c1-200; done
  e1=$(ls -d '$D'/w4/c1/*-*); s=$(date +%s%N); v=$(python3 '$C'/p2h_decl.py verify $e1 '$C'/registry.txt '$D'/w4/s1_w4.decl); echo "W4V us=$(( ($(date +%s%N)-s)/1000 )) $v" | cut -c1-200; done
ls -la '$D'/w4/c1/*/' > $D/w4/w4_cost.txt 2>&1; echo "w4 rc=$? $(date -u +%T)" >> $L
# a P2F lineage with P2H on: base + 2 covered deletions of existential_residual, as P2G's harness runs it (cold path only)
flock /tmp/cettapack-bench.lock env IMG=$D/img_ed RUNS_AFTER=1 NB=0 P2E_ARM_VERSIONS=none WARMN=1 sh $W/bench/sc1/accept/p2g_chain.sh $D/lin_$TAG existential_residual 2 > $D/lin_$TAG.log 2>&1; echo "lineage rc=$? $(date -u +%T)" >> $L
python3 $C/p2h_census.py --registry $C/registry.txt --m1 $W/packs --tsv $D/census_$TAG.tsv $D/e2e_rep1 $D/e2e_$TAG $D/acc_rep1 $D/lin_$TAG > $D/census_$TAG.out 2>&1; echo "census rc=$? $(tail -1 $D/census_$TAG.out)" >> $L
python3 $C/p2h_census.py --registry $C/registry.txt --tsv $D/census_fx2.tsv $D/fx2 > $D/census_fx2.out 2>&1; echo "census fixtures rc=$? $(tail -1 $D/census_fx2.out)" >> $L
echo PHASE2_DONE >> $L
