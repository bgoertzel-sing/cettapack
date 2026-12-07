#!/bin/sh
# p2f flags-off recompare of flagsoff/ (flagsoff.sh's runs): each run has its own ccache dir, and the skel's (pln-load-args)
# line holds that absolute path (the hash dir name is the same). Replace the run-dir prefix by RUN and compare all files
# byte for byte; also show the raw diff lines so the only difference is visible.
O=/home/openclaw/research-agent/projects/cettapack/scratch/p2f/flagsoff
for n in direct smokes machine_failure_inversion toothbrush; do
  d=SAME; nd=0
  for f in $O/p2e.$n/x/*; do b=$(basename $f); g=$O/p2f.$n/x/$b
    [ -f $g ] || { d="$d MISSING:$b"; continue; }
    cmp -s $f $g && continue
    nd=$((nd+$(diff $f $g | grep -c '^<')))
    sed "s#$O/p2e.$n/#RUN/#g" $f > /tmp/fo_a; sed "s#$O/p2f.$n/#RUN/#g" $g > /tmp/fo_b
    cmp -s /tmp/fo_a /tmp/fo_b || d="DIFF:$b"
  done
  for g in $O/p2f.$n/x/*; do [ -f $O/p2e.$n/x/$(basename $g) ] || d="$d EXTRA:$(basename $g)"; done
  cmp -s $O/p2e.$n/o/$n.cold.out $O/p2f.$n/o/$n.cold.out || d="$d DIFF:cold.out"
  ls $O/p2f.$n/ccache/p2f 2>/dev/null | grep -q . && d="$d LINEAGE_WRITTEN"
  echo "FLAGSOFF_NORM $n files=$(ls $O/p2e.$n/x | wc -l) raw_differing_lines=$nd $d"
done
echo FLAGSOFF_CMP_DONE
