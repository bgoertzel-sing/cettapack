#!/bin/sh
# suite kernel side: ff7f692 (reviewed P2A) vs merged branch head, same files, same image
W=/home/openclaw/research-agent/projects/cettapack/wt/p2a-rebase; D=/home/openclaw/research-agent/projects/cettapack/scratch/p2a-rebase; IMG=/home/openclaw/research-agent/projects/cettapack/scratch/p2b/img
mkdir -p $D/src_ff $D/src_m
(cd $W && git archive ff7f692 bench/s1/kernel bench/sc-cov | tar -x -C $D/src_ff)
(cd $W && git archive HEAD bench/s1/kernel bench/sc-cov | tar -x -C $D/src_m)
for v in ff m; do gcc -O2 -ffp-contract=off -o $D/k3_$v $D/src_$v/bench/s1/kernel/pln_kernel3.c -lm || exit 1; done
F="$(cat $W/evidence/p2a-2026-12-05/coverage/files_q.txt) pytests/py_acceptance_s10_t2.metta pytests/py_acceptance_s10_t3.metta pytests/py_acceptance_s25_t3.metta"
echo "$F" > $D/files.txt
KERNEL=$D/k3_ff sh $W/bench/sc-cov/run_kern.sh $D/src_ff/bench/s1/kernel/export_kb3.py $D/kff $IMG $F &
KERNEL=$D/k3_m sh $W/bench/sc-cov/run_kern.sh $D/src_m/bench/s1/kernel/export_kb3.py $D/km $IMG $F &
wait; echo SUITE_DONE > $D/suite.done

