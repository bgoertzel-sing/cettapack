#!/bin/sh
# p4b: copies of P4A's chain scripts with this task's paths (wt/p4b, scratch/p4b, this tree's t_cc, main 572cf8d)
cd /home/openclaw/research-agent/projects/cettapack/scratch; S=p4a; T=p4b
cat > $T/env.sh <<'EOF'
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p4b; D=$P/scratch/p4b; A=$W/bench/sc1/accept
export LD_LIBRARY_PATH=$P/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
export TCC=$D/bin/t_cc FE_CHECK=$P/scratch/p2h/fe_check P3A_TCERT=$P/scratch/p3b/t_cert P4A_KERNEL=$D/bin/pln_kernel4
EOF
for f in e2e_run.sh served_run.sh acc_chain.sh flagsoff.sh; do
  sed -e 's#/scratch/p4a/env.sh#/scratch/p4b/env.sh#g' -e 's#/wt/p4a#/wt/p4b#g' -e 's#D=$P/scratch/p4a#D=$P/scratch/p4b#' -e 's#33f6af8#572cf8d#g' \
      -e 's#^\# p4a (t-2026-12-07-cettapack-sc-p4a-w2-intervals): a copy of P3B.*#\# p4b (t-2026-12-07-cettapack-sc-p4b-exporter-cycle): P4A'"'"'s script with this task'"'"'s paths (wt/p4b, scratch/p4b, this tree'"'"'s t_cc, main 572cf8d)#' $S/$f > $T/$f
done
