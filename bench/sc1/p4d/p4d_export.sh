#!/bin/bash
# p4d_export.sh (P4D order item 4): CPX_SNAP_SHARE on by default and the indexed query scan (CPX_QINDEX, default on) in
# bench/sc1/cpx/cpx_exp.c. usage: p4d_export.sh OUTDIR CORPUS_TSV [ROUNDS]   (run under nice 19; OUTDIR/ledger.txt)
#  1. corpus (the p2c corpus, 97 programs): P4C's exporter at 60bc50a with its defaults (sharing off, main's path) against
#     this tree's exporter with its new defaults, and with CPX_SNAP_SHARE=0; dag, map, err and rc must be byte-identical
#  2. the 10x-w4 family (gen_w4.py --paths 100, sha256 fb1a275c...): export time and peak memory, ROUNDS rounds of
#     before = P4C's exporter with CPX_SNAP_SHARE=1 (its opt-in; P4C's default cannot export the family),
#     share only = this tree with CPX_QINDEX=0, after = this tree's defaults; all outputs byte-identical;
#     once: this tree with CPX_SNAP_SHARE=0 (main's path) under a 3 GB cap
set -u; H=$(cd "$(dirname "$0")" && pwd); WT=$(cd "$H/../../.." && pwd); O=$1; C=$2; RN=${3:-3}; B=$O/bin; mkdir -p "$B" "$O/p4c_src" "$O/c"
L=$O/ledger.txt; : > "$L"; log(){ echo "$*" | tee -a "$L"; }
log "# p4d_export $(date -u +%FT%TZ) head=$(git -C "$WT" rev-parse --short HEAD) dirty=$(git -C "$WT" status --porcelain | grep -v '^??' | wc -l) load=$(cut -d' ' -f1-3 /proc/loadavg) host=$(hostname)"
S=$WT/bench/sc1/cpx; gcc -O2 -ffp-contract=off -o "$B/t_exp" "$S/t_exp.c" "$S/cpx_exp.c" "$S/cpx_term.c" "$S/cpx_util.c" -lm 2>/dev/null || exit 2
git -C "$WT" archive 60bc50a bench/sc1/cpx | tar -x -C "$O/p4c_src"; P=$O/p4c_src/bench/sc1/cpx
gcc -O2 -ffp-contract=off -o "$B/t_exp_p4c" "$P/t_exp.c" "$P/cpx_exp.c" "$P/cpx_term.c" "$P/cpx_util.c" -lm 2>/dev/null || exit 2
log "binaries t_exp(this tree)=$(sha256sum "$B/t_exp" | cut -c1-16) t_exp_p4c(60bc50a)=$(sha256sum "$B/t_exp_p4c" | cut -c1-16) cpx_exp.c=$(sha256sum "$S/cpx_exp.c" | cut -c1-16)"
# 1. corpus
n=0; eqd=0; eqo=0; : > "$O/corpus.txt"
while IFS=$'\t' read -r name f; do n=$((n+1)); c=$O/c
  ( unset CPX_SNAP_SHARE CPX_QINDEX; timeout 300 "$B/t_exp_p4c" "$f" "$c/a.map" > "$c/a.dag" 2> "$c/a.err" ); ra=$?
  ( unset CPX_SNAP_SHARE CPX_QINDEX; timeout 300 "$B/t_exp" "$f" "$c/b.map" > "$c/b.dag" 2> "$c/b.err" ); rb=$?
  ( export CPX_SNAP_SHARE=0; timeout 300 "$B/t_exp" "$f" "$c/o.map" > "$c/o.dag" 2> "$c/o.err" ); ro=$?
  d=""; for x in dag map err; do cmp -s "$c/a.$x" "$c/b.$x" || d="$d $x"; done; [ $ra != $rb ] && d="$d rc"
  e=""; for x in dag map err; do cmp -s "$c/a.$x" "$c/o.$x" || e="$e $x"; done; [ $ra != $ro ] && e="$e rc"
  [ -z "$d" ] && { eqd=$((eqd+1)); d=" BYTE_EQ"; }; [ -z "$e" ] && { eqo=$((eqo+1)); e=" BYTE_EQ"; }
  echo "$name rc=$ra/$rb/$ro new_default:$d share_off:$e" >> "$O/corpus.txt"
done < "$C"
log "corpus new defaults (CPX_SNAP_SHARE, CPX_QINDEX on) vs P4C 60bc50a defaults: BYTE_EQ $eqd/$n"
log "corpus CPX_SNAP_SHARE=0 vs P4C 60bc50a defaults: BYTE_EQ $eqo/$n"
# 2. 10x family
F=$O/w4x10.metta; python3 "$WT/bench/s1/gen_w4.py" --paths 100 --out "$F"
log "family gen_w4.py --paths 100 sha256 $(sha256sum "$F" | cut -d' ' -f1) (P4C: fb1a275c448a710f22dfd4ef9f82b2ad4662724a5949272447d6b2d7ceb39af2) compileadds $(grep -c '^!(compileadd' "$F")"
run(){ tag=$1; shift; s=$(date +%s%N); ( "$@" ) ; rc=$?; ms=$(( ($(date +%s%N)-s)/1000000 ))
  log "export $tag rc=$rc ms=$ms maxrss_kb=$(tail -1 "$O/$tag.err") $(head -1 "$O/$tag.dag") load=$(cut -d' ' -f1 /proc/loadavg)"; }
for r in $(seq 1 "$RN"); do
  run before.r$r sh -c "CPX_SNAP_SHARE=1 /usr/bin/time -f '%M' '$B/t_exp_p4c' '$F' '$O/before.r$r.map' > '$O/before.r$r.dag' 2> '$O/before.r$r.err'"
  run shareonly.r$r sh -c "CPX_QINDEX=0 /usr/bin/time -f '%M' '$B/t_exp' '$F' '$O/shareonly.r$r.map' > '$O/shareonly.r$r.dag' 2> '$O/shareonly.r$r.err'"
  run after.r$r sh -c "unset CPX_SNAP_SHARE CPX_QINDEX; /usr/bin/time -f '%M' '$B/t_exp' '$F' '$O/after.r$r.map' > '$O/after.r$r.dag' 2> '$O/after.r$r.err'"
  for t in shareonly after; do cmp -s "$O/before.r$r.dag" "$O/$t.r$r.dag" && cmp -s "$O/before.r$r.map" "$O/$t.r$r.map" && log "round $r $t byte-identical to before: yes" || log "round $r $t byte-identical to before: NO"; done
  rm -f "$O"/*.r$r.map; done
s=$(date +%s%N); ( ulimit -v 3000000; CPX_SNAP_SHARE=0 CPX_MAX_MB=2900 /usr/bin/time -f '%M' "$B/t_exp" "$F" "$O/off.map" > "$O/off.dag" 2> "$O/off.err" ); rc=$?
log "export share_off (main's path) cap 3 GB rc=$rc ms=$(( ($(date +%s%N)-s)/1000000 )) maxrss_kb=$(tail -1 "$O/off.err") $(head -1 "$O/off.dag")"
rm -f "$F" "$O/off.map"; gzip -f "$O"/*.dag 2>/dev/null
log "P4D_EXPORT_DONE $(date -u +%FT%TZ)"
