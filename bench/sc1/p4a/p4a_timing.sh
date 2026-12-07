#!/bin/sh
# p4a_timing.sh (P4A acceptance 2, order item 6): w2 end to end, warm (signature hit), native under the declared contract
# vs the chainer at budget 100 (the plain program); the plan's method: a fresh process per run, arms interleaved (order
# alternating per round), RUNS rounds, medians; the caller runs it under flock /tmp/cettapack-bench.lock.
# Also the cost ledger per variant (Cs cold build = t_cc MISS with the in-process C export; Vs = oracle + certificate emit
# + replay; Di = the warm key lookup; Tij = pln_kernel4 answering all queries) and the steps of the warm path.
# Per-unit structural check: every native run's output must be byte-equal to the accepted served output, every chainer
# run's output byte-equal to the reference plain output (REF), else the run is marked BAD and the script exits 1.
# usage: p4a_timing.sh OUTDIR RUNS REF_PLAIN_OUT     env: IMG TCC P4A_KERNEL (LD_LIBRARY_PATH for cetta)
set -u
H=$(cd $(dirname $0) && pwd); ROOT=$(cd $H/../../.. && pwd); O=$1; R=$2; REF=$3; rm -rf $O; mkdir -p $O
X=$IMG/examples; S=$H/p4a_serve.sh; REG=$ROOT/bench/sc1/contracts/registry.txt; TV=$IMG/tv_formulas.metta
now() { date +%s%N; }; ms() { echo $(( ($(now)-$1)/1000000 )); }
T=$O/times.tsv; printf 'round\tarm\tms\tok\n' > $T; bad=0
DENY=$O/deny.txt; cat $ROOT/bench/s2/inproc/search_dep.txt $ROOT/bench/s2/inproc/search_dep_s2.txt > $DENY
L=$O/ledger.tsv; printf 'variant\trun\tCs_export_ms\tTij_kernel_ms\tVs_oracle_ms\tVs_emit_ms\tVs_replay_ms\tDi_lookup_ms\tverdict\n' > $L
for v in s0_w2_wmtm:observation:full-closure-interval p4a_w2_exact:observation:full-closure-tv; do n=${v%%:*}; req=${v#*:}
  for i in $(seq 1 $R); do C=$O/cold_$n.$i; rm -rf $C; mkdir -p $C
    K="--kernel $IMG/cetta --chainer $IMG --tvlib $TV --deny $DENY --decl $REG --require $req --use closed"
    s=$(now); set -- $($TCC cc $X/$n.metta $C $K); cs=$(ms $s); E=$(dirname $5)
    if [ $req = observation:full-closure-tv ]; then set -- --serve-tv; else ES=$(sed -n 's/^eps_s *//p' $X/$n.decl); EC=$(sed -n 's/^eps_c *//p' $X/$n.decl); set -- --serve-iv $ES $EC; fi
    s=$(now); $P4A_KERNEL $E/kb.dag $E/kb.map "$@" > $C/served.out; tk=$(ms $s)
    s=$(now); python3 $H/p4a_oracle.py served $C/served.out $C/served.json > /dev/null; python3 $H/p4a_oracle.py oracle $P4A_KERNEL $E/kb.dag $E/kb.map $C/oracle.json $C/oracle.tsv > /dev/null; to=$(ms $s)
    s=$(now); if [ $req = observation:full-closure-tv ]; then python3 $ROOT/bench/sc1/cert/p3a_emit.py --tcert $P4A_KERNEL --tcert-mode exact --registry $REG --override $X/$n.decl --tvlib $TV --entry $E --program $X/$n.metta --name $n --served-iv $C/served.json --oracle $C/oracle.json --out $C/cert.json > $C/emit.out 2>&1
      else python3 $ROOT/bench/sc1/cert/p3a_emit.py --tcert $P4A_KERNEL --tcert-mode exact --p4a-kernel $P4A_KERNEL --p4a-eps "$ES $EC" --registry $REG --override $X/$n.decl --tvlib $TV --entry $E --program $X/$n.metta --name $n --served-iv $C/served.json --oracle $C/oracle.json --out $C/cert.json > $C/emit.out 2>&1; fi; te=$(ms $s)
    s=$(now); python3 $ROOT/bench/sc1/cert/p3a_replay.py $C/cert.json --entry $E --registry $REG --override $X/$n.decl --tvlib $TV --coverage all > $C/replay.out 2>&1; tr=$(ms $s)
    s=$(now); $TCC cc $X/$n.metta $C $K > /dev/null; di=$(ms $s)
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' $n $i $cs $tk $to $te $tr $di "$(cut -d' ' -f1-2 $C/replay.out)" >> $L
  done; done
W=$O/cache; for n in s0_w2_wmtm p4a_w2_exact; do P4A_W2=1 P4A_VERIFY=fg sh $S $X/$n.metta $W > $O/warmup_$n.out; P4A_W2=1 sh $S $X/$n.metta $W > $O/accepted_$n.out; done
grep -h P4A_VERIFY $W/p4a/*.vlog > $O/warmup_verify.txt
r=1; while [ $r -le $R ]; do
  if [ $((r % 2)) = 1 ]; then ARMS="chainer native_iv native_tv"; else ARMS="native_tv native_iv chainer"; fi
  for a in $ARMS; do
    case $a in
      chainer) s=$(now); (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 ./cetta --lang petta --profile extended --space-engine native $X/s0_w2_wmtm.metta > $O/$a.r$r.out 2> $O/$a.r$r.err); t=$(ms $s); ref=$REF ;;
      native_iv) s=$(now); P4A_W2=1 sh $S $X/s0_w2_wmtm.metta $W > $O/$a.r$r.out; t=$(ms $s); ref=$O/accepted_s0_w2_wmtm.out ;;
      native_tv) s=$(now); P4A_W2=1 sh $S $X/p4a_w2_exact.metta $W > $O/$a.r$r.out; t=$(ms $s); ref=$O/accepted_p4a_w2_exact.out ;;
    esac
    ok=OK; cmp -s $O/$a.r$r.out $ref || { ok=BAD; bad=1; }
    printf '%s\t%s\t%s\t%s\n' $r $a $t $ok >> $T
  done; r=$((r+1)); done
ST=$O/steps.tsv; printf 'step\trep\tms\n' > $ST
E=$(for d in $W/*/; do grep -q '"contract": "observation:full-closure-interval"' $d/decl.json 2>/dev/null && echo $d; done | head -1)
K="--kernel $IMG/cetta --chainer $IMG --tvlib $TV --deny $W/p4a/deny.txt --decl $REG --require observation:full-closure-interval --use closed"
ES=$(sed -n 's/^eps_s *//p' $X/s0_w2_wmtm.decl); EC=$(sed -n 's/^eps_c *//p' $X/s0_w2_wmtm.decl)
for i in $(seq 1 20); do
  s=$(now); sh -c 'exit 0'; printf 'sh_start\t%s\t%s\n' $i $(ms $s) >> $ST
  s=$(now); $TCC cc $X/s0_w2_wmtm.metta $W $K --replay $W/p4a/s0_w2_wmtm.cert.json > /dev/null; printf 'tcc_lookup\t%s\t%s\n' $i $(ms $s) >> $ST
  s=$(now); $P4A_KERNEL $E/kb.dag $E/kb.map --serve-iv $ES $EC > /dev/null; printf 'kernel_serve_iv\t%s\t%s\n' $i $(ms $s) >> $ST
  s=$(now); $P4A_KERNEL $E/kb.dag $E/kb.map --serve-tv > /dev/null; printf 'kernel_serve_tv\t%s\t%s\n' $i $(ms $s) >> $ST
  s=$(now); P4A_W2=1 sh $S $X/s0_w2_wmtm.metta $W > /dev/null; printf 'serve_iv_total\t%s\t%s\n' $i $(ms $s) >> $ST
  s=$(now); P4A_W2=1 sh $S $X/p4a_w2_exact.metta $W > /dev/null; printf 'serve_tv_total\t%s\t%s\n' $i $(ms $s) >> $ST
done
P4A_PROFILE=1 $P4A_KERNEL $E/kb.dag $E/kb.map --serve-iv $ES $EC 2> $O/kernel_profile.txt > /dev/null
echo "TIMING_DONE bad=$bad" >> $T
[ $bad = 0 ]
