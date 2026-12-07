# sc-fe-v3 Do 3 forced DIFF through the router: serve fast at once (no gate on the serving path), background gate finds the
# corrupted carried capqc line, drops the replay files, revokes; the next route of the same program takes the full path
export LD_LIBRARY_PATH=/hive/protomega2/work/toolchain/env/lib PATH=/hive/protomega2/work/toolchain/env/bin:$PATH CETTAPACK_FAST_EDIT=1
T=/hive/protomega2/work/tmp/scv3; P=$T/p2diff; rm -rf $P; mkdir -p $P/memo; C=$T/p2canary/bad
X=/hive/protomega2/work/tmp/scp1/img2/examples; W=s0_w3_benchgen; PF=$X/sci_fediff_${W}_e0; S=$PF.src.metta
cd /hive/protomega2/work/v3-wt/bench/sc-fe
python3 -c "import sys; sys.path.insert(0,'../sc-inc'); import edits; edits.apply('$W', 0, '$S')"
python3 fe_rebuild.py $X/$W.metta $P/seedpref --memo $P/memo --seed $X/$W.metta $T/bcap/$W.capture.out > /dev/null
CA="--carry $X/$W.metta $C/pref/acc_$W $C/o/$W.capture.out $T/ve_v3b/rec/$W/fesig.txt"
t0=$(date +%s%N); python3 fe_route.py $S $PF --rec $T/ve_v3b/rec/$W --memo $P/memo --ledger $P/ledger $CA; t1=$(date +%s%N)
echo "route1_ms=$(( (t1-t0)/1000000 )) serve_exists=$(test -f $PF.serve.replay.metta && echo 1 || echo 0)"
while [ ! -s $PF.gate.json ]; do sleep 5; done; cut -c1-300 $PF.gate.json; cut -c1-200 $PF.gate.err
echo "after gate: serve_exists=$(test -f $PF.serve.replay.metta && echo 1 || echo 0) replay_exists=$(test -f $PF.replay.metta && echo 1 || echo 0) revoked=$(wc -l < $P/memo/revoked)"
python3 fe_route.py $S $PF --rec $T/ve_v3b/rec/$W --memo $P/memo --ledger $P/ledger $CA
cat $P/ledger; rm -f $X/sci_fediff_${W}_e0.*; echo DIFF_DONE
