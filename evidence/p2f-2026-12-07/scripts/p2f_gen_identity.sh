#!/bin/sh
# p2d_gen_identity.sh MAINBENCH OUTDIR IMG FILE... : P2D flags-off identity (CETTAPACK_P2D=0, everything else at its default)
# against main 1a50f24 (P2C merged, P2C flags at their default = on). Same steps as p2c_gen_identity.sh: For each program
# (FILE relative to IMG): export with MAIN's exporter, then proof_proto2.py + gen_lazy.py from MAIN and from this tree with
# CETTAPACK_P2C=0 K3_P2C=0 (same prefix, run one after the other), and compare every written file and stdout/stderr.
# With CAPDIR set, also mk_replay.py on the program's 1a capture stdout (replay file, expanded capture).
# Also compares this tree's exporter with K3_P2C=0 against MAIN's (dag, map, stderr). Prints SAME/DIFF per program.
M=$1; O=$2; IMG=$3; shift 3; ROOT=/home/openclaw/research-agent/projects/cettapack/wt/p2f;  # scratch copy: the tree under test, set explicitly mkdir -p $O
for f in "$@"; do
  b=$(basename $f .metta); d=$O/$b; rm -rf $d; mkdir -p $d/m $d/x $d/w
  PYTHONHASHSEED=0 timeout 120 python3 $M/s1/kernel/export_kb3.py $IMG/$f $d/kb.map > $d/kb.dag 2> $d/kb.err
  PYTHONHASHSEED=0 timeout 120 python3 $ROOT/bench/s1/kernel/export_kb3.py $IMG/$f $d/x.map > $d/x.dag 2> $d/x.err
  r=""; cmp -s $d/kb.dag $d/x.dag || r="$r export.dag"; cmp -s $d/kb.map $d/x.map || r="$r export.map"; cmp -s $d/kb.err $d/x.err || r="$r export.err"
  for side in m x; do
    if [ $side = m ]; then B=$M; E=""; else B=$ROOT/bench; E="-u P2F_EDIT -u P2F_GUARD"; fi
    env $E python3 $B/s2/inproc/proof_proto2.py $d/kb.dag $d/kb.map > $d/$side/proto2.out 2> $d/$side/proto2.err
    sed -i 's#File "[^"]*proof_proto2.py"#File "proof_proto2.py"#; s#File "[^"]*tv_order.py"#File "tv_order.py"#' $d/$side/proto2.err
    rm -f $d/w/*; env $E python3 $B/sc1/lazy/gen_lazy.py $IMG/$f $d/kb.dag $d/kb.map $d/m/proto2.out $d/w/p > $d/$side/gen.out 2> $d/$side/gen.err
    # with CAPDIR (dir of 1a capture stdouts <name>.capture.out): mk_replay.py on the same capture
    if [ -n "${CAPDIR:-}" ] && [ -f $CAPDIR/$b.capture.out ]; then env $E python3 $B/sc1/lazy/mk_replay.py $d/w/p $CAPDIR/$b.capture.out $d/w/p.capexp.out > $d/w/mkreplay.out 2>&1; fi
    cp $d/w/* $d/$side/ 2>/dev/null
  done
  for x in $(cd $d/m && ls); do cmp -s $d/m/$x $d/x/$x || r="$r $x"; done
  for x in $(cd $d/x && ls); do [ -f $d/m/$x ] || r="$r +$x"; done
  echo "$b ${r:-SAME}"
done
echo GENID_DONE
