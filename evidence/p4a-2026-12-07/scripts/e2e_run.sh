#!/bin/sh
# p4a (t-2026-12-07-cettapack-sc-p4a-w2-intervals): a copy of P3B's script with the paths of this task (wt/p4a, scratch/p4a, t_cc of this tree, main 33f6af8)
# p3b (from P3A): suite files through the P2F router (accept_p2f.sh, P2F_EDIT=1, P2H and P3A defaults on). usage: e2e_run.sh OUT RUNS STEM...
P=/home/openclaw/research-agent/projects/cettapack; W=${W:-$P/wt/p4a}; D=$P/scratch/p4a
export LD_LIBRARY_PATH=$P/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
export IMG=${IMG:-$D/img_s} TCC=${TCC:-$D/bin/t_cc} FE_CHECK=${FE_CHECK:-$P/scratch/p2h/fe_check} P3A_TCERT=${P3A_TCERT:-$P/scratch/p3b/t_cert} P2F_EDIT=${P2F_EDIT:-1}; O=$1; R=$2; shift 2; rm -rf $O; mkdir -p $O/o; export P2D_MEMO=${P2D_MEMO:-$O/idmemo}
CK=""; if [ "${P3B_CHECKD:-1}" = 1 ] && [ "${P3A_CERT:-1}" = 1 ] && [ "${P2F_EDIT:-1}" = 1 ]; then CK=$O/checkd; sh $W/bench/sc1/cert/p3b_checkd.sh start $CK > $O/checkd.start 2>&1; export P3B_CHECKD_DIR=$CK; fi
for s in "$@"; do f=$(grep -E "(^|/)(test_)?$s\.metta$" $P/scratch/p2c/suite_files.txt | head -1); cp $P/scratch/p2b/img/$f $IMG/examples/e2e_$s.metta
  RUNS=$R sh $W/bench/sc1/accept/accept_p2f.sh $O/$s e2e_$s > $O/$s.accept.out 2>&1; echo "accept $s rc=$?"
  grep -v '^# accept\|^ACCEPT_DONE' $O/$s/log.txt >> $O/log.txt; cp $O/$s/o/* $O/o/ 2>/dev/null; done
[ -n "$CK" ] && sh $W/bench/sc1/cert/p3b_checkd.sh stop $CK >> $O/checkd.start 2>&1
echo E2E_DONE
