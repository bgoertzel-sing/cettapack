#!/bin/sh
# p2g item 4: identity of gen_lazy_inc.py (incremental per form) against the full gen_lazy.py, on every suite and 1a program.
# usage: p2g_geninc_identity.sh OUT IMG GENID_DIR FILE...   (GENID_DIR/<name>/ holds kb.dag, kb.map, m/proto2.out: the inputs
# of P2F's identity run). Per program, three comparisons, each p2g_geninc_cmp.py (every output file + log lines):
#   nomemo   gen_lazy_inc.py without a memo vs gen_lazy.py
#   del2orig memo from the program with its middle top-level form deleted (p2g_delform.py), then the original: incremental vs full
#   orig2del memo from the original, then the variant: incremental vs full gen_lazy.py on the variant
#   negctl   the original's full output vs the variant's incremental output: must be DIFF (the check detects a change)
# Prints "<name> SAME" or "<name> DIFF <which>"; detail.log has every comparison and its GENINC line.
H=$(cd $(dirname $0) && pwd); O=$1; IMG=$2; G=$3; shift 3; mkdir -p $O
for f in "$@"; do
  b=$(basename $f .metta); d=$O/$b; rm -rf $d; mkdir -p $d/v; I=$G/$b; r=""
  [ -f $I/kb.dag ] || { echo "$b NOINPUT"; continue; }
  python3 $H/p2g_delform.py $IMG/$f $d/v/$b.metta
  for c in nomemo del2orig orig2del; do
    mkdir -p $d/$c/ref $d/$c/inc; rm -f $d/$c/memo
    if [ $c = orig2del ]; then P=$d/v/$b.metta; Q=$IMG/$f; else P=$IMG/$f; Q=$d/v/$b.metta; fi
    P2D_IMG=$IMG python3 $H/../lazy/gen_lazy.py $P $I/kb.dag $I/kb.map $I/m/proto2.out $d/$c/ref/p > $d/$c/ref.log 2>&1
    M=""; if [ $c != nomemo ]; then M="GENINC_MEMO=$d/$c/memo"
      env P2D_IMG=$IMG $M python3 $H/gen_lazy_inc.py $Q $I/kb.dag $I/kb.map $I/m/proto2.out $d/$c/pre > /dev/null 2>&1; fi
    env P2D_IMG=$IMG $M python3 $H/gen_lazy_inc.py $P $I/kb.dag $I/kb.map $I/m/proto2.out $d/$c/inc/p > $d/$c/inc.log 2> $d/$c/inc.err; cat $d/$c/inc.log >> $d/$c/inc.err
    x=$(python3 $H/p2g_geninc_cmp.py $d/$c/ref/p $d/$c/inc/p $d/$c/ref.log $d/$c/inc.err); echo "$b $c $x $(grep ^GENINC $d/$c/inc.err)" >> $O/detail.log
    case "$x" in SAME*) ;; *) r="$r $c:$x";; esac
  done
  # negative control: the original's full output against the variant's incremental output must differ
  nc=$(python3 $H/p2g_geninc_cmp.py $d/nomemo/ref/p $d/orig2del/inc/p); case "$nc" in DIFF*) echo "$b negctl detected $nc" >> $O/detail.log;; *) r="$r negctl:not_detected";; esac
  rm -rf $d
  echo "$b ${r:-SAME}"
done
echo GENINC_IDENTITY_DONE
