#!/bin/sh
# review 1 canary for the full replay key (t_cc): each component change must give a new key (MISS), and a changed
# replay file must give NOREPLAY (router runs the chainer). Works on copies; prints PASS/FAIL per case.
# usage: canary_key.sh T_CC IMG WORKDIR
T=$1; I=$2; W=$3; rm -rf $W; mkdir -p $W/img/lib; cp $I/*.metta $W/img/; cp $I/lib/*.metta $W/img/lib/
cp $I/examples/smokes.metta $W/p.metta; echo k1 > $W/kern; echo d1 > $W/deny; echo D1 > $W/kb.dag; echo M1 > $W/kb.map; cp $W/kb.dag $W/kb.dag0; cp $W/kb.map $W/kb.map0
# production form (gen_lazy.py): the loader takes its paths from pln-load-args
printf '(replay)\n(let ($d $m) (pln-load-args) (callPredicate (Predicate (cettapack_pln_load $d $m))))\n(= (pln-load-args) ("%s" "%s"))\n' $W/kb.dag $W/kb.map > $W/rep.metta
O="--kernel $W/kern --chainer $W/img --tvlib $W/img/tv_formulas.metta --deny $W/deny"
st() { $T cc $W/p.metta $W/c $O "$@" | cut -d' ' -f1; }
ck() { [ "$2" = "$3" ] && echo "PASS $1 ($2)" || echo "FAIL $1 (want $3 got $2)"; }
ck cold "$(st)" MISS; $T put $W/p.metta $W/c $O --replay $W/rep.metta > /dev/null
ck warm_replay_ok "$(st --replay $W/rep.metta)" HIT
# v3.2 (review 2 finding 3): the dag/map the replay loads are hashed too
echo x >> $W/kb.dag; ck loaded_dag_edit "$(st --replay $W/rep.metta)" NOREPLAY; cp $W/kb.dag0 $W/kb.dag
echo x >> $W/kb.map; ck loaded_map_edit "$(st --replay $W/rep.metta)" NOREPLAY; cp $W/kb.map0 $W/kb.map
ck loaded_restored "$(st --replay $W/rep.metta)" HIT
ck replay_sha_lists_dag_map "$(grep -c " $W/kb\\.\\(dag\\|map\\)$" $(ls -d $W/c/*/ | head -1)replay.sha)" 2
echo ";x" >> $W/rep.metta; ck replay_changed "$(st --replay $W/rep.metta)" NOREPLAY
echo ";x" >> $W/img/lib/lib_pln.metta; ck chainer_lib_edit "$(st)" MISS
echo ";x" >> $W/img/petta_chainer.metta; ck chainer_root_edit "$(st)" MISS
echo k2 > $W/kern; ck cetta_binary_change "$(st)" MISS
echo ";y" >> $W/img/tv_formulas.metta; ck tvlib_edit "$(st)" MISS
echo d2 > $W/deny; ck deny_edit "$(st)" MISS
ck unchanged_rehit "$(st)" HIT
echo "(extra-fact a b)" >> $W/p.metta; ck kb_edit "$(st)" MISS
