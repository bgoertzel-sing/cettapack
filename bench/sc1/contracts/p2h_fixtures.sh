#!/bin/sh
# P2H fixtures (t-2026-12-07-cettapack-sc-p2h-contracts). usage: p2h_fixtures.sh OUTDIR   (env: IMG = a writable image copy,
# TCC = this task's t_cc; run under flock /tmp/cettapack-bench.lock). Every step uses the production pieces: t_cc (key,
# declaration, load check), proof_proto2.py, gen_lazy.py, the capture run, mk_replay.py (with P2H_DECL), cetta, and for the
# ordered-stream context the router itself (accept_p2f.sh, P2F_EDIT=1, P2H on by default).
# Fixture programs are the printing variants of suite programs (p2h_unwrap_tests.py: !(test (query ..) EXPECTED) -> !(query ..)),
# so that the program itself observes only what it prints: a test comparing a query's full answer (proof term, multiplicity)
# would itself observe more than a weaker contract promises (fixture run fx1 showed exactly that: see RESULT.md).
#  C  2/2 contract test. Program fx_neg_O = negated_facts (printing variant) with the override "contract observation:final-stv".
#     C1 router (context ordered-stream/closed): the pack is REFUSED at load (cold and again warm, after a verified O replay
#        was put in the same entry), the file runs on the chainer, its printed output == the plain run, gates PASS.
#     C2 O context (--require observation:final-stv): the same entry is accepted (HIT); its replay serves query 1 natively
#        (proof term differs from the chainer's, statement and TV equal: mk_replay "p2h observation final-stv"), and the
#        replay output's final-stv observation == the plain run's, while the bytes differ (the pack really is weaker).
#     control: fx_neg_D (same program, no override) is accepted under ordered-stream (p2h_load=OK).
#  M  seeded merge test. Program fx_dir_* = direct (printing variant); its pack's query 0 is seeded with duplicate answers
#     (the DAG's Q line lists the answer node 3 times: a counting-domain pack with duplicate answers; 3, not 2, because
#     pln-join-k has a second clause for exactly two answers, the CTV pair).
#     M1 counting, contract bag: multiplicities kept (the kernel list keeps 3 entries into the capture; the native answers
#        differ from the chainer's single answer as multisets: FALLBACK, query on the chainer, replay output == plain);
#     M2 counting, contract set: the dedup pass needed to call them equal is REFUSED (MERGE_REFUSED), FALLBACK;
#     M3 control, bool, contract set: dedup legal, SERVE, and the replay prints the answer several times: as a set of lines
#        the output equals the plain run's.
#  S  scope: lookups with --use open (reuse outside the closed program) on packs with a P9 fold (trace-fitted order), a P7
#     ground fold and a plain fact pack: REFUSED; the same packs with --use closed: accepted.
set -u
OUT=${1:?out}; H=$(cd $(dirname $0) && pwd); SC1=$(cd $H/.. && pwd); ROOT=$(cd $SC1/../.. && pwd); A=$SC1/accept
P=/home/openclaw/research-agent/projects/cettapack; IMG=${IMG:?image}; X=$IMG/examples; TCC=${TCC:?t_cc}; REG=$H/registry.txt
rm -rf $OUT; mkdir -p $OUT/o; R=$OUT/results.txt; : > $R
cat $ROOT/bench/s2/inproc/search_dep.txt $ROOT/bench/s2/inproc/search_dep_s2.txt > $OUT/deny.txt
K="--kernel $IMG/cetta --chainer $IMG --tvlib $IMG/tv_formulas.metta --deny $OUT/deny.txt --decl $REG"
src() { f=$(grep -E "(^|/)(test_)?$1\.metta$" $P/scratch/p2c/suite_files.txt | head -1); cp $P/scratch/p2b/img/$f $X/$2.metta; }
srcu() { f=$(grep -E "(^|/)(test_)?$1\.metta$" $P/scratch/p2c/suite_files.txt | head -1); python3 $H/p2h_unwrap_tests.py $P/scratch/p2b/img/$f $X/$2.metta > /dev/null; }
crun() { (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 timeout 600 ./cetta --lang petta --profile extended --space-engine native $1 > $2 2> $2.err); echo $?; }
res() { echo "$*" | tee -a $R; }
# build NAME CC REQUIRE: key + pack + proofs + lazy files + capture + mk_replay (P2H_DECL) -> $OUT/o/NAME.*; sets E (entry dir)
build() { n=$1; CC=$2; r=$($TCC cc $X/$n.metta $CC $K --require $3 --use closed); echo "LOOKUP $n require=$3: $r" >> $OUT/lookups.txt
  set -- $r; DAG=$5; MAP=$(dirname $DAG)/kb.map; E=$(dirname $DAG)
  [ -n "${SEED:-}" ] && python3 $H/p2h_seed_dup.py $DAG 0 $SEED >> $OUT/lookups.txt
  python3 $ROOT/bench/s2/inproc/proof_proto2.py $DAG $MAP > $OUT/o/$n.proto2.out 2> $OUT/o/$n.proto2.err
  env P2D_IMG=$IMG python3 $SC1/lazy/gen_lazy.py $X/$n.metta $DAG $MAP $OUT/o/$n.proto2.out $X/acc_$n > $OUT/o/$n.gen.log 2>&1
  crun $X/acc_$n.capture.metta $OUT/o/$n.cap.out > $OUT/o/$n.cap.rc
  env P2H_DECL=$E/decl.json python3 $SC1/lazy/mk_replay.py $X/acc_$n $OUT/o/$n.cap.out $OUT/o/$n.capexp.out > $OUT/o/$n.mk.log 2>&1; echo $? > $OUT/o/$n.mk.rc
  crun $X/acc_$n.replay.metta $OUT/o/$n.rep.out > $OUT/o/$n.rep.rc; crun $X/$n.metta $OUT/o/$n.plain.out > $OUT/o/$n.plain.rc; }
obs() { python3 $H/p2h_decl.py observe final-stv $1; }
echo "# p2h fixtures $(date -u +%FT%TZ) head=$(git -C $ROOT rev-parse --short HEAD) tcc=$(sha256sum $TCC | cut -c1-16) cetta=$(sha256sum $IMG/cetta | cut -c1-16)" | tee -a $R

# ---------------- C: 2/2 contract test ----------------
srcu negated_facts fx_neg_O; echo "contract observation:final-stv" > $X/fx_neg_O.decl; srcu negated_facts fx_neg_D; rm -f $X/fx_neg_D.decl
RA=$OUT/router1; rm -f $X/acc_fx_neg_O.* $X/acc_fx_neg_D.*
env P2F_EDIT=1 RUNS=1 FE_CHECK=$P/scratch/p2h/fe_check sh $A/accept_p2f.sh $RA fx_neg_O fx_neg_D > $OUT/router1.out 2>&1
grep -h "P2H_REFUSED\|^FINAL\|^GATE" $RA/log.txt > $OUT/router1.key.txt; grep -h "^COLD" $RA/log.txt | grep -o "^COLD [a-zA-Z_]*\| p2h_[a-z_]*=[^ ]*" | tr -d '\n' >> $OUT/router1.key.txt; echo >> $OUT/router1.key.txt
c1a=FAIL; grep -q "^P2H_REFUSED fx_neg_O at load: contract:observation:final-stv<ordered-stream" $RA/log.txt && grep -q "^FINAL fx_neg_O state=chainer" $RA/log.txt && grep -q "^GATE fx_neg_O r1 replay_vs_plain=PASS" $RA/log.txt && cmp -s $RA/o/fx_neg_O.cold.out $RA/o/fx_neg_O.coldplain.out && c1a=PASS
res "C1a router cold, fx_neg_O (contract observation:final-stv), context ordered-stream: refused at load, chainer, printed == plain, gate PASS: $c1a"
ctl=FAIL; grep -q "^COLD fx_neg_D .* p2h_load=OK" $RA/log.txt && ! grep -q "P2H_REFUSED fx_neg_D" $RA/log.txt && ctl=PASS
res "C0 control fx_neg_D (no override, ordered-stream): accepted at load (p2h_load=OK): $ctl"
# C2: the O context, same entry (the router's ccache)
build fx_neg_O $RA/ccache observation:final-stv
obs $OUT/o/fx_neg_O.rep.out > $OUT/o/fx_neg_O.rep.obs; obs $OUT/o/fx_neg_O.plain.out > $OUT/o/fx_neg_O.plain.obs
c2=FAIL; grep -q "SERVE p2h observation final-stv" $X/acc_fx_neg_O.closedq.log && [ "$(cat $OUT/o/fx_neg_O.rep.rc)" = "$(cat $OUT/o/fx_neg_O.plain.rc)" ] && \
  cmp -s $OUT/o/fx_neg_O.rep.obs $OUT/o/fx_neg_O.plain.obs && ! cmp -s $OUT/o/fx_neg_O.rep.out $OUT/o/fx_neg_O.plain.out && c2=VERIFIED
res "closedq decisions: $(grep -c SERVE $X/acc_fx_neg_O.closedq.log) SERVE, $(grep -c 'SERVE p2h observation' $X/acc_fx_neg_O.closedq.log) of them by the O contract; replay vs plain bytes: $(cmp -s $OUT/o/fx_neg_O.rep.out $OUT/o/fx_neg_O.plain.out && echo SAME || echo DIFF); final-stv observation: $(cmp -s $OUT/o/fx_neg_O.rep.obs $OUT/o/fx_neg_O.plain.obs && echo EQ || echo DIFF)"
# the O replay verified under its observation -> put (as vcommit does after its gate)
[ $c2 = VERIFIED ] && $TCC put $X/fx_neg_O.metta $RA/ccache $K --replay $X/acc_fx_neg_O.replay.metta >> $OUT/lookups.txt
cp $X/acc_fx_neg_O.replay.metta $OUT/o/fx_neg_O.O.replay.metta
lo=$($TCC cc $X/fx_neg_O.metta $RA/ccache $K --require observation:final-stv --use closed --replay $X/acc_fx_neg_O.replay.metta); echo "LOOKUP O: $lo" >> $OUT/lookups.txt
ls_=$($TCC cc $X/fx_neg_O.metta $RA/ccache $K --require ordered-stream --use closed --replay $X/acc_fx_neg_O.replay.metta); echo "LOOKUP ordered-stream: $ls_" >> $OUT/lookups.txt
c2b=FAIL; [ "${lo%% *}" = HIT ] && [ "${ls_%% *}" = REFUSED ] && c2b=PASS
# the O consumer serves the HIT replay; the ordered-stream consumer runs the chainer
crun $X/acc_fx_neg_O.replay.metta $OUT/o/fx_neg_O.Oserve.out > /dev/null; crun $X/fx_neg_O.metta $OUT/o/fx_neg_O.Sserve.out > /dev/null
obs $OUT/o/fx_neg_O.Oserve.out > $OUT/o/fx_neg_O.Oserve.obs
c2c=FAIL; cmp -s $OUT/o/fx_neg_O.Oserve.obs $OUT/o/fx_neg_O.plain.obs && cmp -s $OUT/o/fx_neg_O.Sserve.out $OUT/o/fx_neg_O.plain.out && c2c=PASS
res "C2 O context, same entry: lookup --require observation:final-stv = ${lo%% *} ($(echo $lo | sed -n 's/.* p2h=\([^ ]*\).*/\1/p')), --require ordered-stream = ${ls_%% *} ($(echo $ls_ | sed -n 's/.* p2h=\([^ ]*\).*/\1/p')): $c2b; O-served output's final-stv == plain's, ordered-stream consumer's bytes == plain: $c2c; replay verified under O: $c2"
# C1b: the router again, warm, on the same state: the entry now holds a verified O replay, and is still refused
env P2F_EDIT=1 RUNS=1 FE_CHECK=$P/scratch/p2h/fe_check sh $A/accept_p2f.sh $RA fx_neg_O > $OUT/router2.out 2>&1
grep -h "P2H_REFUSED\|^FINAL\|^GATE\|^fx_neg_O replay r1" $RA/log.txt | tail -4 > $OUT/router2.key.txt
c1b=FAIL; [ "$(grep -c '^P2H_REFUSED fx_neg_O' $RA/log.txt)" = 2 ] && grep "^FINAL fx_neg_O" $RA/log.txt | tail -1 | grep -q "state=chainer" && grep "^fx_neg_O replay r1" $RA/log.txt | tail -1 | grep -q "sigst=KEEP" && grep "^GATE fx_neg_O r1" $RA/log.txt | tail -1 | grep -q "replay_vs_plain=PASS" && c1b=PASS
res "C1b router warm (entry holds the verified O replay): refused again at load, chainer, gate PASS: $c1b"
cc2=FAIL; [ $c1a = PASS ] && [ $c1b = PASS ] && [ $c2 = VERIFIED ] && [ $c2b = PASS ] && [ $c2c = PASS ] && cc2=PASS
res "CONTRACT_TEST 2/2: refused where ordered-stream is required (C1a, C1b) and accepted where observation:final-stv is declared and required (C2): $cc2"

# ---------------- M: seeded merge test ----------------
for v in bag:counting set:counting set:bool; do c=${v%%:*}; w=${v##*:}; n=fx_dir_${c}_${w}; srcu direct $n; printf 'contract %s\nweight %s\n' $c $w > $X/$n.decl
  SEED=3 build $n $OUT/mcc $c
  res "$n: $(grep '^CLOSEDQ 0 ' $X/acc_$n.closedq.log)"
  res "  $n capture line of query 0 (N K): $(grep -o '^(capqc 0 [0-9]* [0-9]* ' $OUT/o/$n.cap.out | head -1)"
  res "  $n decl verify: $(python3 $H/p2h_decl.py verify $E $REG $X/$n.decl | cut -c1-120)"
done
m1=FAIL; grep -q "^(capqc 0 3 3 " $OUT/o/fx_dir_bag_counting.cap.out && grep -q "^CLOSEDQ 0 .*FALLBACK p2h contract bag: multisets differ (kernel [0-9]*, chainer 1)" $X/acc_fx_dir_bag_counting.closedq.log && cmp -s $OUT/o/fx_dir_bag_counting.rep.out $OUT/o/fx_dir_bag_counting.plain.out && m1=PASS
m2=FAIL; grep -q "^CLOSEDQ 0 .*FALLBACK MERGE_REFUSED dedup on a counting-domain pack" $X/acc_fx_dir_set_counting.closedq.log && cmp -s $OUT/o/fx_dir_set_counting.rep.out $OUT/o/fx_dir_set_counting.plain.out && m2=PASS
sort -u $OUT/o/fx_dir_set_bool.rep.out > $OUT/o/b.rep.set; sort -u $OUT/o/fx_dir_set_bool.plain.out > $OUT/o/b.plain.set
dup=$(grep -c "Grandfather a c" $OUT/o/fx_dir_set_bool.rep.out); dupp=$(grep -c "Grandfather a c" $OUT/o/fx_dir_set_bool.plain.out)
m3=FAIL; grep -q "^CLOSEDQ 0 .*SERVE p2h contract set: same support (dedup legal: weight bool)" $X/acc_fx_dir_set_bool.closedq.log && cmp -s $OUT/o/b.rep.set $OUT/o/b.plain.set && [ $dup -gt $dupp ] && m3=PASS
res "M1 counting pack, contract bag, seeded duplicate: multiplicities kept (multiset compare 2 vs 1 -> FALLBACK), replay output == plain: $m1"
res "M2 counting pack, contract set: dedup pass refused (MERGE_REFUSED), query on the chainer, replay output == plain: $m2"
res "M3 control, bool pack, contract set: dedup allowed (SERVE); replay prints the duplicate (lines naming (Grandfather a c): replay $dup, plain $dupp); as a set of lines equal to plain: $m3"
mm=FAIL; [ $m1 = PASS ] && [ $m2 = PASS ] && mm=PASS; res "MERGE_TEST 1/1 (counting keeps multiplicities, dedup refused): $mm; control (bool dedup allowed): $m3"

# ---------------- S: scope ----------------
sp=0; sn=0; for s in base_rate_cache test direct; do n=fx_scope_$s; src $s $n; rm -f $X/$n.decl
  ro=$($TCC cc $X/$n.metta $OUT/scc $K --require ordered-stream --use open); rc=$($TCC cc $X/$n.metta $OUT/scc $K --require ordered-stream --use closed)
  echo "LOOKUP scope $n open: $ro" >> $OUT/lookups.txt; echo "LOOKUP scope $n closed: $rc" >> $OUT/lookups.txt
  ok=FAIL; [ "${ro%% *}" = REFUSED ] && { [ "${rc%% *}" = HIT ] || [ "${rc%% *}" = MISS ]; } && ok=PASS; [ $ok = PASS ] && sp=$((sp+1)); sn=$((sn+1))
  res "S $s: use open -> ${ro%% *} ($(echo $ro | sed -n 's/.* p2h=\([^ ]*\).*/\1/p')); use closed -> ${rc%% *}: $ok"; done
res "SCOPE_FIXTURE $sp/$sn (closed-program packs refused in an open context, accepted in their closed program)"
echo FIXTURES_DONE | tee -a $R
