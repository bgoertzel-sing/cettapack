#!/bin/sh
# p2d (copied from P2C, paths changed): fast-edit verdicts (same as evidence/p2b-v2-2026-12-06/fe/fe_run.sh with this branch's paths; image + 1a captures from acc_chain.sh TAG=${TAG:-acc})
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p2d; D=$P/scratch/p2d; TAG=${TAG:-acc}; I=$D/img_$TAG
gcc -O2 -o $D/fe_check $W/bench/sc-fe/fe_check.c -lm || exit 2
cp $P/scratch/s1-popos-run/s1_w4.metta $I/examples/s1_w4.metta
rm -rf $D/basecap; mkdir -p $D/basecap; for f in $D/$TAG/o/*.capture.out; do ln -sf $f $D/basecap/; done
# w4: no 1a capture on this host; its plain chainer stdout (s1-popos run r1, same program sha 45a0711a) stands in for the merge flag
ln -sf $P/scratch/s1-popos-run/w4/chainer/r1/s1_w4.stdout $D/basecap/s1_w4.capture.out
export SCX=$I/examples/ IMG=$I BASECAP_DIR=$D/basecap FE_CHECK=$D/fe_check
rm -rf $D/fe; mkdir -p $D/fe
python3 $W/bench/sc-fe/fe_edits.py $I $D/fe $D/fe_check > $D/fe_edits.log 2>&1; echo "fe_edits rc=$?" >> $D/fe_edits.log
