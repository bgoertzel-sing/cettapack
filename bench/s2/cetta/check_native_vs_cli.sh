#!/bin/sh
# check_native_vs_cli.sh DAGDIR BINDIR: in-process wrapper (pln_native_test) vs pln_kernel3 CLI on every *.r1.dag.
# Compares Q values bit-exactly (CLI node field stripped). Prints one line per dag and a total; exit 1 on any diff.
D=${1:?dagdir}; B=${2:?bindir}; bad=0; n=0
for f in "$D"/*.r1.dag; do n=$((n+1)); b=$(basename "$f" .r1.dag)
  "$B/pln_native_test" "$f" > "${TMPDIR:-.}"/nat.$$ 2>&1
  "$B/pln_kernel3" "$f" 2>&1 | awk '/^Q /{print $1,$2,$4,$5}' > "${TMPDIR:-.}"/cli.$$
  grep -v ' none$' "${TMPDIR:-.}"/nat.$$ > "${TMPDIR:-.}"/nat2.$$
  q=$(wc -l < "${TMPDIR:-.}"/cli.$$)
  if cmp -s "${TMPDIR:-.}"/nat2.$$ "${TMPDIR:-.}"/cli.$$; then echo "SAME $b q=$q"; else echo "DIFF $b q=$q"; bad=$((bad+1)); fi
done
rm -f "${TMPDIR:-.}"/nat.$$ "${TMPDIR:-.}"/nat2.$$ "${TMPDIR:-.}"/cli.$$
echo "TOTAL dags=$n diff=$bad"; [ $bad -eq 0 ]
