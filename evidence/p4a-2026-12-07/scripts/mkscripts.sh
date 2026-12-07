#!/bin/sh
cd /home/openclaw/research-agent/projects/cettapack/scratch; S=p3b; T=p4a
cat > $T/env.sh <<'EOF'
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p4a; D=$P/scratch/p4a; A=$W/bench/sc1/accept
export LD_LIBRARY_PATH=$P/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
export TCC=$D/bin/t_cc FE_CHECK=$P/scratch/p2h/fe_check P3A_TCERT=$P/scratch/p3b/t_cert P4A_KERNEL=$D/bin/pln_kernel4
EOF
for f in e2e_run.sh served_run.sh acc_chain.sh flagsoff.sh; do
  sed -e 's#/scratch/p3b/env.sh#/scratch/p4a/env.sh#g' -e 's#/wt/p3b#/wt/p4a#g' -e 's#D=$P/scratch/p3b#D=$P/scratch/p4a#' \
      -e 's#:-$D/img}#:-$D/img_s}#g' -e 's#$D/t_cc#$D/bin/t_cc#g' -e 's#$D/t_cert#$P/scratch/p3b/t_cert#g' -e 's#1048a41#33f6af8#g' \
      -e 's#TM=$P/scratch/p2h/t_cc#TM=$D/main_tcc/t_cc#' -e 's#p3b\\|P3B\\|checkd\\|CHECKD#p3b\\|P3B\\|checkd\\|CHECKD\\|p4a\\|P4A\\|CKD_TIMEOUT#' $S/$f > $T/$f
  sed -i '2i # p4a (t-2026-12-07-cettapack-sc-p4a-w2-intervals): a copy of P3B'"'"'s script with the paths of this task (wt/p4a, scratch/p4a, t_cc of this tree, main 33f6af8)' $T/$f
done
grep -n 'IMG=\|TCC\|wt/p\|scratch/p\|33f6af8\|TM=\|P4A' $T/e2e_run.sh $T/served_run.sh $T/acc_chain.sh $T/flagsoff.sh | cut -c1-200
