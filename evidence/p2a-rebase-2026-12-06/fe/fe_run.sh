#!/bin/sh
W=/home/openclaw/research-agent/projects/cettapack/wt/p2a-rebase; D=/home/openclaw/research-agent/projects/cettapack/scratch/p2a-rebase
cp /home/openclaw/research-agent/projects/cettapack/scratch/s1-popos-run/s1_w4.metta $D/img/examples/s1_w4.metta
mkdir -p $D/basecap; for f in $D/acc/o/*.capture.out; do ln -sf $f $D/basecap/; done
# w4: no 1a capture on this host; its plain chainer stdout (s1-popos run r1, same program sha 45a0711a) stands in for the merge flag
ln -sf /home/openclaw/research-agent/projects/cettapack/scratch/s1-popos-run/w4/chainer/r1/s1_w4.stdout $D/basecap/s1_w4.capture.out
export SCX=$D/img/examples/ IMG=$D/img BASECAP_DIR=$D/basecap FE_CHECK=$D/fe_check
rm -rf $D/fe; mkdir -p $D/fe
python3 $W/bench/sc-fe/fe_edits.py $D/img $D/fe $D/fe_check > $D/fe_edits.log 2>&1; echo "fe_edits rc=$?" >> $D/fe_edits.log

