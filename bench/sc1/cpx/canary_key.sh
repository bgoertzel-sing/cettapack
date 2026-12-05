#!/bin/sh
# review 1 canary for the full replay key (t_cc): each component change must give a new key (MISS), and a changed
# replay file must give NOREPLAY (router runs the chainer). Works on copies; prints PASS/FAIL per case.
# usage: canary_key.sh T_CC IMG WORKDIR
T=$1; I=$2; W=$3; rm -rf $W; mkdir -p $W/img/lib; cp $I/*.metta $W/img/; cp $I/lib/*.metta $W/img/lib/
cp $I/examples/smokes.metta $W/p.metta; echo k1 > $W/kern; echo d1 > $W/deny; echo "(replay)" > $W/rep.metta
O="--kernel $W/kern --chainer $W/img --tvlib $W/img/tv_formulas.metta --deny $W/deny"
st() { $T cc $W/p.metta $W/c $O "$@" | cut -d' ' -f1; }
ck() { [ "$2" = "$3" ] && echo "PASS $1 ($2)" || echo "FAIL $1 (want $3 got $2)"; }
ck cold "$(st)" MISS; $T put $W/p.metta $W/c $O --replay $W/rep.metta > /dev/null
ck warm_replay_ok "$(st --replay $W/rep.metta)" HIT
echo ";x" >> $W/rep.metta; ck replay_changed "$(st --replay $W/rep.metta)" NOREPLAY
echo ";x" >> $W/img/lib/lib_pln.metta; ck chainer_lib_edit "$(st)" MISS
echo ";x" >> $W/img/petta_chainer.metta; ck chainer_root_edit "$(st)" MISS
echo k2 > $W/kern; ck cetta_binary_change "$(st)" MISS
echo ";y" >> $W/img/tv_formulas.metta; ck tvlib_edit "$(st)" MISS
echo d2 > $W/deny; ck deny_edit "$(st)" MISS
ck unchanged_rehit "$(st)" HIT
echo "(extra-fact a b)" >> $W/p.metta; ck kb_edit "$(st)" MISS
