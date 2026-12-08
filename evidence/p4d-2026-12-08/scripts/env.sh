P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p4d; D=$P/scratch/p4d/acc; A=$W/bench/sc1/accept
export LD_LIBRARY_PATH=$P/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
export TCC=$D/bin/t_cc FE_CHECK=$P/scratch/p2h/fe_check P3A_TCERT=$P/scratch/p3b/t_cert P4A_KERNEL=$D/bin/pln_kernel4
