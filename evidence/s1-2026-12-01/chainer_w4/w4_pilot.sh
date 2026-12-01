#!/bin/sh
# S1 step 5: chainer w4 pilot (sanity gate: 1 run, timeout 1800) on cetta-base, same runner cmd as run_workloads L88-90.
. /hive/protomega/work/cetta-toolchain/env.sh >/dev/null 2>&1
P=/hive/protomega/work/pln-s1
export PATH=$P/shim:/hive/protomega/work/cetta-toolchain/env/bin:$PATH
export LD_LIBRARY_PATH=$P/zlib/lib:$(dirname $(find $P/swipl -name 'libswipl.so*' | head -n 1)):$LD_LIBRARY_PATH
IMG=$P/wt/build/s0/image-base; O=$P/out/w4_pilot; mkdir -p $O
cp $P/w4.metta $IMG/examples/s1_w4.metta
( cd $IMG && env CETTA_PETTA_SEARCH_MACHINE=1 $P/shim/gnutime -f '%e %U %S %M' -o $O/s1_w4.r1.time timeout 1800 ./cetta --lang petta --profile extended --space-engine native examples/s1_w4.metta > $O/s1_w4.r1.stdout 2> $O/s1_w4.r1.stderr ); echo $? > $O/s1_w4.r1.exit
echo "w4 pilot exit=$(cat $O/s1_w4.r1.exit) time=$(cat $O/s1_w4.r1.time | tail -n 1)"
rm -f $IMG/examples/s1_w4.metta
echo W4PILOT_DONE
rm -rf $P/run.claim
