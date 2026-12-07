#!/bin/sh
# p2f setup: own image (make_image.sh, P2C's cetta-sc1 binary as P2E), fe_check built from the unchanged fe_check.c, t_cc copied from P2E.
set -eu
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p2f; D=$P/scratch/p2f
CETTA=$P/scratch/p2d/cetta-p2c-final
CHAINER_REPO=$P/scratch/survey/PeTTaChainer PETTA_REPO=$P/scratch/survey/PeTTa WMTM_FIXTURE=$P/scratch/survey/wmtm/tests/fixtures/synthetic/wmtm_state.json sh $W/bench/sc1/make_image.sh $D/img_acc $CETTA > $D/make_image_acc.log 2>&1
cp $P/scratch/s1-popos-run/s1_w4.metta $D/img_acc/examples/s1_w4.metta
gcc -O2 -o $D/fe_check $W/bench/sc-fe/fe_check.c -lm
cp $P/scratch/p2e/t_cc $D/t_cc
echo "img cetta=$(sha256sum $D/img_acc/cetta | cut -c1-16) w4=$(sha256sum $D/img_acc/examples/s1_w4.metta | cut -c1-16) fe_check=$(sha256sum $D/fe_check | cut -c1-16) fe_check.c=$(sha256sum $W/bench/sc-fe/fe_check.c | cut -c1-16) t_cc=$(sha256sum $D/t_cc | cut -c1-16)"
