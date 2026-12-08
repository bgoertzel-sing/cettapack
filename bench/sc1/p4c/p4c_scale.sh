#!/bin/bash
# p4c_scale.sh (P4C order items 2-4): the scale test end to end, from the generator to the replayed certificates.
# usage: p4c_scale.sh OUTDIR [ROUNDS]      (run under nice 19; writes OUTDIR/ledger.txt with every check)
#  1. canary: w4 (gen_w4.py defaults, sha 45a0711a...) through the same export and kernels; its 20 answers must equal
#     pln_kernel4 --exact (the production exact kernel) and S1's committed kernel2 answers
#  2. the 10x-w4 family: gen_w4.py --paths 100 (seed 20261201, the committed default); sha256 of generator and family
#  3. export: the C exporter (t_exp) with CPX_SNAP_SHARE=1 (without it the export does not finish: quadratic, OOM);
#     hash-consing on and off; values of both equal
#  4. timings: pln_prune --exact / --prune 1e-3 1e-3 (product and Frechet) / --sonly, R = 101 per query, ROUNDS rounds
#  5. tables: p4c_table.py against pln_kernel4 --exact (oracle): containment, measured error <= certified bound, speed
#  6. soundness control on pruned answers: --force D for D = 2 4 6, product and Frechet
#  7. certificates (eps and forced) replayed by p4c_replay.py (all 200 answers each), and p4c_seeds.py bad certificates
set -u; H=$(cd "$(dirname "$0")" && pwd); WT=$(cd "$H/../../.." && pwd); O=$1; RN=${2:-3}; mkdir -p "$O/bin" "$O/st" "$O/rp"
L=$O/ledger.txt; : > "$L"; log(){ echo "$*" | tee -a "$L"; }
log "# p4c_scale $(date -u +%FT%TZ) head=$(git -C "$WT" rev-parse --short HEAD) dirty=$(git -C "$WT" status --porcelain | grep -v '^??' | wc -l) load=$(cut -d' ' -f1-3 /proc/loadavg) host=$(hostname) cpus=$(nproc)"
gcc -O2 -ffp-contract=off -o "$O/bin/t_exp" "$WT/bench/sc1/cpx/t_exp.c" "$WT/bench/sc1/cpx/cpx_exp.c" "$WT/bench/sc1/cpx/cpx_term.c" "$WT/bench/sc1/cpx/cpx_util.c" -lm 2>/dev/null || exit 2
gcc -O2 -ffp-contract=off -o "$O/bin/pln_kernel4" "$WT/bench/s1/kernel/pln_kernel4.c" -lm || exit 2
gcc -O2 -ffp-contract=off -Wno-unused-function -I"$WT/bench/s1/kernel" -o "$O/bin/pln_prune" "$H/pln_prune.c" -lm || exit 2
log "binaries t_exp=$(sha256sum "$O/bin/t_exp" | cut -c1-16) pln_kernel4=$(sha256sum "$O/bin/pln_kernel4" | cut -c1-16) pln_prune=$(sha256sum "$O/bin/pln_prune" | cut -c1-16) gcc=$(gcc -dumpversion)"
B=$O/bin; G=$WT/bench/s1/gen_w4.py
# 1. canary
python3 "$G" --out "$O/w4.metta"; log "canary w4 sha256 $(sha256sum "$O/w4.metta" | cut -d' ' -f1) (expected 45a0711ab32ba365a9cee984e3ca8fcb145b079eae5792fbdb098a4a4814afb4)"
"$B/t_exp" "$O/w4.metta" "$O/w4.map" > "$O/w4.dag" 2> "$O/w4.err"; CPX_SNAP_SHARE=1 "$B/t_exp" "$O/w4.metta" "$O/w4s.map" > "$O/w4s.dag" 2> "$O/w4s.err"
cmp -s "$O/w4.dag" "$O/w4s.dag" && cmp -s "$O/w4.map" "$O/w4s.map" && log "canary CPX_SNAP_SHARE byte-identical on w4: yes" || log "canary CPX_SNAP_SHARE byte-identical on w4: NO"
"$B/pln_kernel4" "$O/w4.dag" "$O/w4.map" --exact | grep '^R' > "$O/w4.oracle"; "$B/pln_prune" "$O/w4.dag" --exact 3 > "$O/w4.exact"; "$B/pln_prune" "$O/w4.dag" --prune 1e-3 1e-3 3 > "$O/w4.prune"
python3 "$H/p4c_table.py" "$O/w4.oracle" "$O/w4.exact" "$O/w4.prune" --label=canary-w4 > "$O/w4.table.tsv" 2> "$O/w4.table.sum"; log "canary table rc=$? $(head -1 "$O/w4.table.sum")"
K2=$WT/evidence/s1-2026-12-01/w4k_r3/kernel/r1/w4.out
if [ -f "$K2" ]; then python3 - "$K2" "$O/w4.oracle" >> "$L" <<'EOF'
import sys,re
k2=[l for l in open(sys.argv[1]) if 'STV' in l]; o=[l.split() for l in open(sys.argv[2])]
vals=[tuple(float(x) for x in re.findall(r'STV ([0-9.e+-]+) ([0-9.e+-]+)',l)[-1]) for l in k2]
ok=sum(1 for a,b in zip(vals,o) if abs(a[0]-float.fromhex(b[5]))<1e-12 and abs(a[1]-float.fromhex(b[6]))<1e-12)
print('canary vs S1 kernel2 answers (printed decimals, 1e-12): %d/%d' % (ok, len(o)))
EOF
else log "canary vs S1 kernel2: reference file not in this tree ($K2)"; fi
# 2. family
python3 "$G" --paths 100 --out "$O/w4x10.metta"
log "family gen_w4.py --paths 100 seed=20261201 gen_w4.py sha256 $(sha256sum "$G" | cut -d' ' -f1) gen_workloads.py sha256 $(sha256sum "$WT/bench/s0/gen_workloads.py" | cut -d' ' -f1)"
log "family sha256 $(sha256sum "$O/w4x10.metta" | cut -d' ' -f1) compileadds $(grep -c '^!(compileadd' "$O/w4x10.metta") queries $(grep -c '^!(collapse' "$O/w4x10.metta")"
# 3. export
for hc in 1 0; do s=$(date +%s%N); CPX_SNAP_SHARE=1 K3_HASHCONS=$hc /usr/bin/time -f '%M' "$B/t_exp" "$O/w4x10.metta" "$O/w4x10.hc$hc.map" > "$O/w4x10.hc$hc.dag" 2> "$O/w4x10.hc$hc.err"; rc=$?
  log "export hashcons=$hc rc=$rc ms=$(( ($(date +%s%N)-s)/1000000 )) maxrss_kb=$(tail -1 "$O/w4x10.hc$hc.err") $(head -1 "$O/w4x10.hc$hc.dag") ops: $(awk 'NR>1{print $1}' "$O/w4x10.hc$hc.dag" | sort | uniq -c | tr '\n' ' ') dag_sha256=$(sha256sum "$O/w4x10.hc$hc.dag" | cut -c1-16)"; done
D=$O/w4x10.hc0.dag; M=$O/w4x10.hc0.map   # timings on the un-shared DAG: every query owns its 161-node tree (the larger test)
"$B/pln_kernel4" "$D" "$M" --exact | grep '^R' > "$O/st/oracle.txt"; "$B/pln_kernel4" "$O/w4x10.hc1.dag" "$O/w4x10.hc1.map" --exact | grep '^R' | awk '{$4=""; print}' > "$O/st/oracle_hc1.v"
awk '{$4=""; print}' "$O/st/oracle.txt" > "$O/st/oracle_hc0.v"; cmp -s "$O/st/oracle_hc0.v" "$O/st/oracle_hc1.v" && log "family values hashcons on = off: $(wc -l < "$O/st/oracle_hc1.v") answers bit-identical" || log "family values hashcons on != off"
log "oracle answers $(wc -l < "$O/st/oracle.txt") empty $(awk '$5==1' "$O/st/oracle.txt" | wc -l)"
# 4. timings (one round = the four kernels in turn)
for r in $(seq 1 "$RN"); do
  "$B/pln_prune" "$D" --exact 101 > "$O/st/exact.r$r"; "$B/pln_prune" "$D" --prune 1e-3 1e-3 101 > "$O/st/prune.r$r"
  P4C_AND=frechet "$B/pln_prune" "$D" --prune 1e-3 1e-3 101 > "$O/st/prunef.r$r"; "$B/pln_prune" "$D" --sonly 101 > "$O/st/sonly.r$r"
  log "round $r load=$(cut -d' ' -f1 /proc/loadavg) exact_ms=$(awk '{s+=$4} END{printf "%.3f", s/1e6}' "$O/st/exact.r$r") pruned_ms=$(awk '{s+=$4} END{printf "%.3f", s/1e6}' "$O/st/prune.r$r") pruned_frechet_ms=$(awk '{s+=$4} END{printf "%.3f", s/1e6}' "$O/st/prunef.r$r") strength_only_ms=$(awk '{s+=$4} END{printf "%.3f", s/1e6}' "$O/st/sonly.r$r")"; done
EX=$(ls "$O"/st/exact.r* | paste -sd,); PR=$(ls "$O"/st/prune.r* | paste -sd,); PF=$(ls "$O"/st/prunef.r* | paste -sd,)
python3 "$H/p4c_table.py" "$O/st/oracle.txt" "$EX" "$PR" --label=eps1e-3-product > "$O/st/table_product.tsv" 2> "$O/st/sum_product.txt"; log "table product rc=$?"; cat "$O/st/sum_product.txt" >> "$L"
python3 "$H/p4c_table.py" "$O/st/oracle.txt" "$EX" "$PF" --label=eps1e-3-frechet > "$O/st/table_frechet.tsv" 2> "$O/st/sum_frechet.txt"; log "table frechet rc=$?"; cat "$O/st/sum_frechet.txt" >> "$L"
# 6. soundness control
for d in 2 4 6; do for m in product frechet; do P4C_AND=$m "$B/pln_prune" "$D" --force $d 5 > "$O/st/force$d.$m"
  python3 "$H/p4c_table.py" "$O/st/oracle.txt" "$O/st/exact.r1" "$O/st/force$d.$m" --label=force-depth$d-$m > "$O/st/table_force$d.$m.tsv" 2> "$O/st/sum_force$d.$m.txt"; log "table force$d $m rc=$?"; cat "$O/st/sum_force$d.$m.txt" >> "$L"; done; done
# 7. certificates and replay
"$B/pln_prune" "$D" --cert 1e-3 1e-3 > "$O/rp/eps_product.cert"; P4C_AND=frechet "$B/pln_prune" "$D" --cert 1e-3 1e-3 > "$O/rp/eps_frechet.cert"
for d in 2 4 6; do "$B/pln_prune" "$D" --cert-force $d > "$O/rp/force"$d"_product.cert"; P4C_AND=frechet "$B/pln_prune" "$D" --cert-force $d > "$O/rp/force"$d"_frechet.cert"; done
for c in eps_product eps_frechet force2_product force2_frechet force4_product force4_frechet force6_product force6_frechet; do
  s=$(date +%s%N); python3 "$H/p4c_replay.py" "$D" "$O/rp/$c.cert" > "$O/rp/$c.replay"; rc=$?; log "replay $c rc=$rc ms=$(( ($(date +%s%N)-s)/1000000 )) $(tail -1 "$O/rp/$c.replay")"; done
python3 "$H/p4c_seeds.py" "$O/rp/eps_product.cert" "$O/rp/force4_product.cert" "$O/seeds" > /dev/null; ns=0; nok=0; : > "$O/seeds/result.tsv"
while IFS=$'\t' read -r n e; do python3 "$H/p4c_replay.py" "$D" "$O/seeds/$n.cert" > "$O/seeds/$n.replay"; g=$(grep -m1 '^REJECT' "$O/seeds/$n.replay" | cut -d' ' -f5); [ -z "$g" ] && g=ACCEPT
  ns=$((ns+1)); [ "$g" = "$e" ] && nok=$((nok+1)); printf '%s\t%s\t%s\n' "$n" "$e" "$g" >> "$O/seeds/result.tsv"; done < "$O/seeds/expected.tsv"
log "seeds $nok/$ns with the expected verdict (12 bad certificates rejected with the expected reason, 2 nulls accepted)"
log "P4C_SCALE_DONE $(date -u +%FT%TZ)"
