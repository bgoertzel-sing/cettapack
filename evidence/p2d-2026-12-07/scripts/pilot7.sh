cd /home/openclaw/research-agent/projects/cettapack/scratch/p2d
export LD_LIBRARY_PATH=/home/openclaw/research-agent/projects/cettapack/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux
sh e2e_run.sh $PWD/pilot7 1 base_rate_cache or_inversion_conditioned_merge existential_residual explicit_exists query_materialize forward_backward_compose
rm -rf pilot7a; P2D_MEMO=$PWD/pilot7a/idmemo IMG=$PWD/img_acc TCC=$PWD/t_cc RUNS=1 sh ../../wt/p2d/bench/sc1/accept/accept_p2d.sh $PWD/pilot7a s0_w3_benchgen stationops_fold_inverse machine_failure_inversion
echo PILOT7_DONE
