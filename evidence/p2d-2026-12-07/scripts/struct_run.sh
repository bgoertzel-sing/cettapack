cd /home/openclaw/research-agent/projects/cettapack/scratch/p2d
P2D_COLD_VERIFY=struct IMG=$PWD/img_acc TCC=$PWD/t_cc sh e2e_run.sh $PWD/e2e_struct 1 $(cat e2e_stems.txt)
echo STRUCT_DONE
