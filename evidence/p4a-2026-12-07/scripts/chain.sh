#!/bin/sh
# p4a chain (detached): rebuild the binaries from the frozen head, pilot (sanity gate), suite RUNS=3, 1a RUNS=3, flags off
# (both variants, against main 33f6af8), fixtures, joint tests, then the P4A evidence. Every timed step under the bench
# lock, sequentially.
. /home/openclaw/research-agent/projects/cettapack/scratch/p4a/env.sh
L=$D/chain.log; LK=/tmp/cettapack-bench.lock; F=$W/bench/sc1/p4a
echo "chain start $(date -u +%FT%TZ) head=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l) load=$(cut -d' ' -f1-3 /proc/loadavg)" > $L
(cd $W/bench/s1/kernel && gcc -O2 -ffp-contract=off -Wall -o $D/bin/pln_kernel4 pln_kernel4.c -lm 2> $D/build_k4.log); echo "build pln_kernel4 rc=$?" >> $L
(cd $W/bench/sc1/cpx && gcc -O2 -ffp-contract=off -Wall -o $D/bin/t_cc t_cc.c cpx_cache.c cpx_exp.c cpx_term.c cpx_util.c -lm 2> $D/build_tcc.log); echo "build t_cc rc=$?" >> $L
echo "binaries pln_kernel4=$(sha256sum $D/bin/pln_kernel4 | cut -c1-16) t_cc=$(sha256sum $D/bin/t_cc | cut -c1-16) t_cc_main33f6af8=$(sha256sum $D/main_tcc/t_cc | cut -c1-16) t_cert=$(sha256sum $P3A_TCERT | cut -c1-16) cetta=$(sha256sum $D/img_s/cetta | cut -c1-16) tvlib=$(sha256sum $D/img_s/tv_formulas.metta | cut -c1-16)" >> $L
# ---- pilot (sanity gate: the production router with this tree; a forced bad certificate must be dropped)
rm -f $D/img_s/examples/acc_*
flock $LK env IMG=$D/img_s P3A_FORCE_BADCERT=e2e_base_rate_cache sh $D/e2e_run.sh $D/pilot 1 direct base_rate_cache existential_residual explicit_exists > $D/pilot.log 2>&1; echo "pilot rc=$? $(date -u +%T)" >> $L
pd=$(grep -c '^P3A_CERT e2e_direct emit=ok replay=ACCEPT' $D/pilot/log.txt); pb=$(grep -c '^P3A_CERT_REJECT e2e_base_rate_cache.*TV_MISMATCH' $D/pilot/log.txt)
echo "pilot gate direct_accept=$pd badcert_reject=$pb" >> $L
if [ "$pd" -lt 1 ] || [ "$pb" -lt 1 ]; then echo "PILOT_FAILED: stop" >> $L; exit 1; fi
# ---- suite RUNS=3, 1a RUNS=3
rm -f $D/img_s/examples/acc_*; echo "pre-suite load=$(cut -d' ' -f1-3 /proc/loadavg)" >> $L
flock $LK sh $D/served_run.sh $D/e2e_rep1 3 > $D/e2e_rep1.log 2>&1; echo "suite rep1 rc=$? $(date -u +%T)" >> $L
mkdir -p $D/suite_x; cp $D/img_s/examples/acc_e2e_* $D/suite_x/ 2>/dev/null; echo "suite_x snapshot $(ls $D/suite_x | wc -l) files" >> $L
echo "pre-1a load=$(cut -d' ' -f1-3 /proc/loadavg)" >> $L
flock $LK sh $D/acc_chain.sh > $D/acc_chain.out 2>&1; echo "1a rc=$? $(date -u +%T)" >> $L
mkdir -p $D/acc_x; cp $D/img_acc/examples/acc_* $D/acc_x/ 2>/dev/null; echo "acc_x snapshot $(ls $D/acc_x | wc -l) files" >> $L
# ---- flags off against main 33f6af8
for m in same maint; do flock $LK env MODE=$m sh $D/flagsoff.sh > $D/flagsoff_$m.log 2>&1; echo "flagsoff $m rc=$? $(date -u +%T) $(grep -c SAME $D/flagsoff_$m.log) SAME" >> $L; done
# ---- fixtures (P2H's, the quantum fixtures with checks on and disabled, the partial-stream fixture) and joint tests
rm -rf $D/img_fx; cp -a $D/img_s $D/img_fx; rm -f $D/img_fx/examples/acc_*
flock $LK env IMG=$D/img_fx TCC=$D/bin/t_cc sh $W/bench/sc1/contracts/p2h_fixtures.sh $D/fx > $D/fx.out 2>&1; echo "p2h fixtures rc=$? $(date -u +%T)" >> $L
python3 $W/bench/sc1/contracts/p3b_qfixtures.py $D/img_fx $D/qfx > $D/qfx.out 2>&1; echo "quantum fixtures rc=$? $(tail -1 $D/qfx.out)" >> $L
python3 $W/bench/sc1/contracts/p3b_qfixtures.py $D/img_fx $D/qfx_off --disable-checks > $D/qfx_off.out 2>&1; echo "quantum fixtures, checks disabled rc=$? $(tail -1 $D/qfx_off.out)" >> $L
rm -rf $D/img_sp; cp -a $D/img_s $D/img_sp; rm -f $D/img_sp/examples/acc_*
flock $LK env IMG=$D/img_sp sh $W/bench/sc1/lazy/sp_fixture.sh $D/sp > $D/sp.out 2>&1; echo "partial-stream fixture rc=$? $(date -u +%T)" >> $L
mkdir -p $D/tests; (cd $W/kernel/joint_bounds && make > $D/tests/jb_make.log 2>&1 && python3 -m unittest > $D/tests/joint_bounds_unittest.log 2>&1); echo "joint_bounds rc=$?" >> $L
(cd $W/kernel/joint && make > $D/tests/joint_make.log 2>&1 && python3 -m unittest > $D/tests/joint_unittest.log 2>&1); echo "joint rc=$?" >> $L
# ---- P4A evidence
E=$D/ev; rm -rf $E; mkdir -p $E; export IMG=$D/img; X=$IMG/examples; REF=$P/scratch/p3b/acc_rep1/o/s0_w2_wmtm.plain.r1.out; SV=$F/p4a_serve.sh
sh $F/p4a_contract_test.sh $E/contract > $E/contract.out 2>&1; echo "contract test rc=$? $(grep -c '^CONTRACT_LOAD' $E/contract.out) loads" >> $L
C=$E/serve; for n in s0_w2_wmtm p4a_w2_exact; do s=$(date +%s%N); P4A_W2=1 P4A_VERIFY=fg sh $SV $X/$n.metta $C > $E/$n.cold.out; echo "serve $n cold+verify ms=$(( ($(date +%s%N)-s)/1000000 )) $(tail -1 $C/p4a/$n.vlog | cut -d'|' -f1)" >> $L
  for i in 1 2; do P4A_W2=1 sh $SV $X/$n.metta $C > $E/$n.warm$i.out; cmp -s $E/$n.warm$i.out $E/$n.cold.out && echo "serve $n warm$i SAME_AS_COLD" >> $L || echo "serve $n warm$i DIFF" >> $L; done; done
flock $LK sh -c "env -u P4A_W2 sh $SV $X/s0_w2_wmtm.metta $E/serve_off > $E/default_off.out"; cmp -s $E/default_off.out $REF && echo "default (P4A_W2 unset): chainer output SAME as the plain b100 output" >> $L || echo "default (P4A_W2 unset): DIFF" >> $L
B=$E/badcert; P4A_W2=1 P4A_VERIFY=fg P4A_FORCE_BADCERT=1 sh $SV $X/s0_w2_wmtm.metta $B > $E/badcert1.out; echo "badcert forced: $(tail -1 $B/p4a/s0_w2_wmtm.vlog | cut -c1-260)" >> $L
P4A_W2=1 P4A_VERIFY=off sh $SV $X/s0_w2_wmtm.metta $B > $E/badcert2.out; echo "badcert next request: $( [ -f $B/p4a/s0_w2_wmtm.cert.json ] && echo cert-present || echo no-accepted-cert) lookup=$($TCC cc $X/s0_w2_wmtm.metta $B --kernel $IMG/cetta --chainer $IMG --tvlib $IMG/tv_formulas.metta --deny $B/p4a/deny.txt --decl $W/bench/sc1/contracts/registry.txt --require observation:full-closure-interval --use closed --replay $B/p4a/s0_w2_wmtm.cert.json | cut -d' ' -f1)" >> $L
for n in s0_w2_wmtm p4a_w2_exact; do python3 $F/p4a_oracle.py check $C/p4a/$n.oracle.json $C/p4a/$n.cert.json > $E/oracle_check_$n.tsv; echo "oracle $n $(tail -1 $E/oracle_check_$n.tsv)" >> $L; done
cp $C/p4a/s0_w2_wmtm.oracle.tsv $E/oracle_values.tsv
python3 $F/p4a_oracle.py chainer $REF 14 $E/chainer_b100.json > /dev/null
python3 $F/p4a_ratio.py $C/p4a/s0_w2_wmtm.oracle.json $C/p4a/s0_w2_wmtm.cert.json $E/chainer_b100.json $E/w2_answers.tsv >> $L
EN=$(for d in $C/*/; do grep -q '"contract": "observation:full-closure-interval"' $d/decl.json 2>/dev/null && echo $d; done | head -1)
python3 $F/p4a_seeds.py $C/p4a/s0_w2_wmtm.cert.json $EN $W/bench/sc1/contracts/registry.txt $X/s0_w2_wmtm.decl $IMG/tv_formulas.metta $E/seeds 20261210 > $E/seeds.out 2>&1; echo "seeds $(tail -1 $E/seeds.out)" >> $L
python3 $F/p4a_eps_table.py $D/bin/pln_kernel4 $EN/kb.dag $EN/kb.map 0x1p-16:0x1p-10 0x1p-13:0x1p-7 0x1p-10:0x1p-6 0x1p-8:0x1p-4 0x1p-6:0x1p-3 > $E/eps_sensitivity.tsv 2>&1; echo "eps table rc=$?" >> $L
python3 $W/bench/sc1/cert/p4a_zero_change.py $E/zero_change.tsv $P/scratch/p3b/t_cert_all $D/bin/pln_kernel3 $D/bin/pln_kernel4 $P/scratch/p3b/router_ctx.list $P/scratch/p3b/w134 $P/scratch/p3b/brag $EN > $E/zero_change.out 2>&1; echo "zero change $(tail -1 $E/zero_change.out)" >> $L
sh $D/recheck_old.sh > $E/recheck_old.out 2>&1; echo "recheck old certificates: $(grep -c '^RECHECK ' $E/recheck_old.out) lines, fails=$(grep -c RECHECK_FAIL $E/recheck_old.out)" >> $L
for n in s0_w2_wmtm p4a_w2_exact; do EE=$(for d in $C/*/; do grep -q "\"contract\": \"$( [ $n = s0_w2_wmtm ] && echo observation:full-closure-interval || echo observation:full-closure-tv)\"" $d/decl.json 2>/dev/null && echo $d; done | head -1)
  python3 $W/bench/sc1/cert/p3a_independence.py $W/bench/sc1/cert/p3a_replay.py $IMG/tv_formulas.metta $E/indep_$n $C/p4a/$n.cert.json --entry $EE --registry $W/bench/sc1/contracts/registry.txt --override $X/$n.decl --tvlib $IMG/tv_formulas.metta --coverage all > $E/indep_$n.out 2>&1; echo "independence $n rc=$?" >> $L; done
flock $LK env IMG=$D/img_s sh $F/p4a_fifo_test.sh $E/fifo e2e_direct > $E/fifo.out 2>&1; echo "fifo test rc=$? $(grep -c '^FIFO_TEST ' $E/fifo.out) lines" >> $L
flock $LK sh $F/p4a_timing.sh $E/timing 3 $REF > $E/timing.out 2>&1; echo "timing rc=$? $(date -u +%T)" >> $L
echo CHAIN_DONE >> $L
