P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p3b; D=$P/scratch/p3b; A=$W/bench/sc1/accept
export LD_LIBRARY_PATH=$P/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
export TCC=$D/t_cc FE_CHECK=$P/scratch/p2h/fe_check P3A_TCERT=$D/t_cert
