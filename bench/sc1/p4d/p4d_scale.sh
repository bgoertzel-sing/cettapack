#!/bin/bash
# p4d_scale.sh (P4D order items 1-3): the weak-family scale test, from the generator to the replayed certificates.
# usage: p4d_scale.sh OUTDIR [ROUNDS]      (run under nice 19; writes OUTDIR/ledger.txt with every check)
#  1. canaries: (a) gen_w4d.py's direct DAG emitter byte-identical to t_exp's export of its metta on three pilot sizes;
#     (b) S1's w4 through pln_td: exact answers equal pln_kernel4 --exact, nothing pruned (all gains 1, as P4C found);
#     (c) a DAG with one shared node: pln_td refuses (exit 9), the replayer rejects NOT_A_TREE; (d) a pilot family
#     (closures of 1.1M nodes, 20 queries) through the whole pipeline (tables, certificates, replay) before the big run
#  2. the family: gen_w4d.py --pool-depth 11 --top-depth 3 --pool 30 --queries 200 (seed 20261208, the default);
#     sha256 of the generator and the family; structure check (every closure a 9,565,937-node tree); parameter ranges
#  3. oracle: pln_kernel4 --exact (the production exact kernel, an independent binary)
#  4. timings, ROUNDS rounds: pln_td --exact R=3 (P4C's exact kernel, unchanged), --prune 1e-3 1e-3 product R=5 and
#     Frechet R=3; tables by p4c_table.py against the oracle (containment, measured error <= E_s, exact bits)
#  5. ablations on 10 queries: P4D_GAIN=one (P4C's And gain 1); P4C's own pruned kernel (pln_prune, full-DAG)
#  6. certificates (eps 1e-3 product and Frechet, eps 1e-4 product), replayed by p4d_replay.py; p4d_seeds.py bad
#     certificates replayed against the family
set -u; H=$(cd "$(dirname "$0")" && pwd); WT=$(cd "$H/../../.." && pwd); O=$1; RN=${2:-3}; mkdir -p "$O/bin" "$O/st" "$O/rp" "$O/canary" "$O/abl"
L=$O/ledger.txt; : > "$L"; log(){ echo "$*" | tee -a "$L"; }
log "# p4d_scale $(date -u +%FT%TZ) head=$(git -C "$WT" rev-parse --short HEAD) dirty=$(git -C "$WT" status --porcelain | grep -v '^??' | wc -l) load=$(cut -d' ' -f1-3 /proc/loadavg) host=$(hostname) cpus=$(nproc)"
B=$O/bin; K=$WT/bench/s1/kernel; X=$WT/bench/sc1/cpx
gcc -O2 -ffp-contract=off -o "$B/t_exp" "$X/t_exp.c" "$X/cpx_exp.c" "$X/cpx_term.c" "$X/cpx_util.c" -lm 2>/dev/null || exit 2
gcc -O2 -ffp-contract=off -o "$B/pln_kernel4" "$K/pln_kernel4.c" -lm || exit 2
gcc -O2 -ffp-contract=off -Wno-unused-function -I"$K" -o "$B/pln_td" "$H/pln_td.c" -lm || exit 2
gcc -O2 -ffp-contract=off -Wno-unused-function -I"$K" -o "$B/pln_prune" "$WT/bench/sc1/p4c/pln_prune.c" -lm || exit 2
log "binaries t_exp=$(sha256sum "$B/t_exp" | cut -c1-16) pln_kernel4=$(sha256sum "$B/pln_kernel4" | cut -c1-16) pln_td=$(sha256sum "$B/pln_td" | cut -c1-16) pln_prune(p4c)=$(sha256sum "$B/pln_prune" | cut -c1-16) gcc=$(gcc -dumpversion)"
G=$H/gen_w4d.py; T=$WT/bench/sc1/p4c/p4c_table.py; RP=$H/p4d_replay.py; C=$O/canary
# 1a. emitter = t_exp
i=0; for cfg in "--pool-depth 2 --top-depth 1 --pool 4 --queries 5" "--pool-depth 4 --top-depth 2 --pool 10 --queries 30 --seed 7" "--pool-depth 6 --top-depth 2 --pool 12 --queries 40 --seed 11"; do i=$((i+1))
  python3 "$G" $cfg --metta "$C/p$i.metta" --dag "$C/p$i.direct.dag" --map "$C/p$i.direct.map"
  "$B/t_exp" "$C/p$i.metta" "$C/p$i.texp.map" > "$C/p$i.texp.dag" 2> "$C/p$i.texp.err"; rc=$?
  cmp -s "$C/p$i.direct.dag" "$C/p$i.texp.dag" && cmp -s "$C/p$i.direct.map" "$C/p$i.texp.map" && eq=yes || eq=NO
  log "canary emitter $cfg: t_exp rc=$rc $(head -1 "$C/p$i.texp.dag") compileadds=$(grep -c '^!(compileadd' "$C/p$i.metta") direct DAG and map byte-identical to t_exp: $eq"; done
# 1b. w4
python3 "$WT/bench/s1/gen_w4.py" --out "$C/w4.metta"; log "canary w4 sha256 $(sha256sum "$C/w4.metta" | cut -d' ' -f1) (expected 45a0711ab32ba365a9cee984e3ca8fcb145b079eae5792fbdb098a4a4814afb4)"
"$B/t_exp" "$C/w4.metta" "$C/w4.map" > "$C/w4.dag" 2> "$C/w4.err"
"$B/pln_kernel4" "$C/w4.dag" "$C/w4.map" --exact | grep '^R' > "$C/w4.oracle"; "$B/pln_td" "$C/w4.dag" --exact 3 > "$C/w4.exact"; "$B/pln_td" "$C/w4.dag" --prune 1e-3 1e-3 3 > "$C/w4.prune"
grep '^P' "$C/w4.prune" > "$C/w4.P"; python3 "$T" "$C/w4.oracle" "$C/w4.exact" "$C/w4.P" --label=canary-w4 > "$C/w4.tsv" 2> "$C/w4.sum"; log "canary w4 table rc=$? $(head -1 "$C/w4.sum")"
# 1c. tree check
python3 "$G" --pool-depth 4 --top-depth 2 --pool 10 --queries 3 --dag "$C/t.dag" --map "$C/t.map"
r0=$(awk '$1=="Q" && $2==0 {print $4}' "$C/t.dag"); a0=$(awk -v r=$r0 '$1=="M" && $2==r {print $3}' "$C/t.dag")
awk -v a=$a0 '$1=="A" && $2==a {$5=$4} {print}' "$C/t.dag" > "$C/t_shared.dag"; awk -v a=$a0 '$1=="A" && $2==a' "$C/t_shared.dag" >> "$L"
"$B/pln_td" "$C/t_shared.dag" --prune 1e-3 1e-3 1 > /dev/null 2> "$C/t_shared.err"; log "canary shared node: pln_td rc=$? (expected 9) $(head -1 "$C/t_shared.err")"
"$B/pln_td" "$C/t.dag" --cert 1e-3 1e-3 > "$C/t.cert"; python3 "$RP" "$C/t_shared.dag" "$C/t.cert" > "$C/t_shared.replay"; log "canary shared node: replay rc=$? $(grep -m1 '^REJECT' "$C/t_shared.replay" | cut -c1-120)"
python3 "$RP" "$C/t.dag" "$C/t.cert" > "$C/t.replay"; log "canary unshared: replay rc=$? $(tail -1 "$C/t.replay")"
# 1d. pilot family
python3 "$G" --pool-depth 9 --top-depth 3 --pool 30 --queries 20 --dag "$C/pilot.dag" --map "$C/pilot.map"
"$B/pln_kernel4" "$C/pilot.dag" "$C/pilot.map" --exact | grep '^R' > "$C/pilot.oracle"; "$B/pln_td" "$C/pilot.dag" --exact 3 > "$C/pilot.exact"
"$B/pln_td" "$C/pilot.dag" --prune 1e-3 1e-3 5 | grep '^P' > "$C/pilot.P"; python3 "$T" "$C/pilot.oracle" "$C/pilot.exact" "$C/pilot.P" --label=pilot > "$C/pilot.tsv" 2> "$C/pilot.sum"; prc=$?
log "pilot table rc=$prc"; cat "$C/pilot.sum" >> "$L"
"$B/pln_td" "$C/pilot.dag" --cert 1e-3 1e-3 > "$C/pilot.cert"; python3 "$RP" "$C/pilot.dag" "$C/pilot.cert" > "$C/pilot.replay"; rrc=$?; log "pilot replay rc=$rrc $(tail -1 "$C/pilot.replay")"
if [ $prc != 0 ] || [ $rrc != 0 ]; then log "PILOT_FAILED: stop"; exit 1; fi
# 2. family
D=$O/w4d.dag; M=$O/w4d.map; FAM="--pool-depth 11 --top-depth 3 --pool 30 --queries 200"
s=$(date +%s); python3 "$G" $FAM --dag "$D" --map "$M"; log "family gen_w4d.py $FAM seed=20261208 (default) s=$(( $(date +%s)-s ))"
log "generator sha256 gen_w4d.py $(sha256sum "$G" | cut -d' ' -f1)"
log "family sha256 dag $(sha256sum "$D" | cut -d' ' -f1) map $(sha256sum "$M" | cut -d' ' -f1) $(head -1 "$D") ops: $(awk 'NR>1{print $1}' "$D" | sort | uniq -c | tr '\n' ' ')"
"$B/pln_td" "$D" --size > "$O/st/size.txt"; log "structure $(awk '$5==9565937 && $7==4782969 && $9==2391484 && $11==2391484 && $13=="yes"' "$O/st/size.txt" | wc -l)/$(wc -l < "$O/st/size.txt") queries: closure 9565937 nodes (4782969 L, 2391484 M, 2391484 A), a tree"
awk 'BEGIN{ls=2;lS=-1;ps=2;pS=-1;ns=2;nS=-1;gs=2;gS=-1} $1=="L"{if($3<ls)ls=$3;if($3>lS)lS=$3;sl+=$3;nl++} $1=="M"{if($4<ps)ps=$4;if($4>pS)pS=$4;if($6<ns)ns=$6;if($6>nS)nS=$6;g=$4-$6;if(g<gs)gs=g;if(g>gS)gS=g;sg+=g;nm++} END{printf "parameters: leaf s [%s, %s] mean %.4f; rule P.s [%s, %s]; N.s [%s, %s]; gain P.s-N.s [%.4f, %.4f] mean %.4f; leaves %d rules %d\n",ls,lS,sl/nl,ps,pS,ns,nS,gs,gS,sg/nm,nl,nm}' "$D" >> "$L"
# 3. oracle
s=$(date +%s); "$B/pln_kernel4" "$D" "$M" --exact | grep '^R' > "$O/st/oracle.txt"; log "oracle answers $(wc -l < "$O/st/oracle.txt") empty $(awk '$5==1' "$O/st/oracle.txt" | wc -l) s=$(( $(date +%s)-s ))"
python3 -c "
import sys,statistics; v=[float.fromhex(l.split()[5]) for l in open(sys.argv[1])]; c=[float.fromhex(l.split()[6]) for l in open(sys.argv[1])]
print('oracle root strength min %.4g median %.4g max %.4g; confidence min %.6g median %.6g max %.6g' % (min(v), statistics.median(v), max(v), min(c), statistics.median(c), max(c)))" "$O/st/oracle.txt" >> "$L"
# 4. timings
for r in $(seq 1 "$RN"); do
  "$B/pln_td" "$D" --exact 3 > "$O/st/exact.r$r"
  "$B/pln_td" "$D" --prune 1e-3 1e-3 5 > "$O/st/prune_raw.r$r"; grep '^P' "$O/st/prune_raw.r$r" > "$O/st/prune.r$r"; grep '^I' "$O/st/prune_raw.r$r" > "$O/st/info.r$r"
  P4C_AND=frechet "$B/pln_td" "$D" --prune 1e-3 1e-3 3 > "$O/st/prunef_raw.r$r"; grep '^P' "$O/st/prunef_raw.r$r" > "$O/st/prunef.r$r"; grep '^I' "$O/st/prunef_raw.r$r" > "$O/st/infof.r$r"
  log "round $r load=$(cut -d' ' -f1 /proc/loadavg) exact_ms=$(awk '{s+=$4} END{printf "%.3f", s/1e6}' "$O/st/exact.r$r") pruned_product_ms=$(awk '{s+=$4} END{printf "%.3f", s/1e6}' "$O/st/prune.r$r") pruned_frechet_ms=$(awk '{s+=$4} END{printf "%.3f", s/1e6}' "$O/st/prunef.r$r")"; done
EX=$(ls "$O"/st/exact.r* | paste -sd,); PR=$(ls "$O"/st/prune.r* | paste -sd,); PF=$(ls "$O"/st/prunef.r* | paste -sd,)
python3 "$T" "$O/st/oracle.txt" "$EX" "$PR" --label=eps1e-3-product > "$O/st/table_product.tsv" 2> "$O/st/sum_product.txt"; log "table product rc=$?"; cat "$O/st/sum_product.txt" >> "$L"
python3 "$T" "$O/st/oracle.txt" "$EX" "$PF" --label=eps1e-3-frechet > "$O/st/table_frechet.tsv" 2> "$O/st/sum_frechet.txt"; log "table frechet rc=$?"; cat "$O/st/sum_frechet.txt" >> "$L"
for f in info infof; do awk -v t=$f '{n++; l+=$4; if($4>mx)mx=$4; s+=$5; b+=$6; fb[$7]++} END{printf "%s r1: answers %d live+frontier nodes mean %.0f max %d; ladder steps mean %.1f; box steps mean %.2f; exact fallbacks: ladder exhausted %d, box-step cap %d (no-pruning answers: see p4d_summary.py)\n", t, n, l/n, mx, s/n, b/n, fb[1]+0, fb[2]+0}' "$O/st/$f.r1" >> "$L"; done
# 5. ablations (10 queries)
Q10=$O/abl/q10.dag; grep -v '^Q' "$D" > "$Q10"; grep '^Q' "$D" | head -10 >> "$Q10"
"$B/pln_td" "$Q10" --exact 3 > "$O/abl/exact"; grep '^R' "$O/st/oracle.txt" | head -10 > "$O/abl/oracle"
s=$(date +%s); P4D_GAIN=one "$B/pln_td" "$Q10" --prune 1e-3 1e-3 1 > "$O/abl/gain1_raw"; grep '^P' "$O/abl/gain1_raw" > "$O/abl/gain1"
python3 "$T" "$O/abl/oracle" "$O/abl/exact" "$O/abl/gain1" --label=ablation-gain1 > "$O/abl/gain1.tsv" 2> "$O/abl/gain1.sum"; log "ablation P4D_GAIN=one rc=$? s=$(( $(date +%s)-s ))"; cat "$O/abl/gain1.sum" >> "$L"
awk '$1=="I"{n++; l+=$4} END{printf "ablation gain1: mean live+frontier nodes %.0f of 9565937\n", l/n}' "$O/abl/gain1_raw" >> "$L"
s=$(date +%s); timeout 3600 "$B/pln_prune" "$Q10" --prune 1e-3 1e-3 1 > "$O/abl/p4c"; prc=$?
python3 "$T" "$O/abl/oracle" "$O/abl/exact" "$O/abl/p4c" --label=ablation-p4c-kernel > "$O/abl/p4c.tsv" 2> "$O/abl/p4c.sum"; log "ablation P4C pln_prune rc=$prc table rc=$? s=$(( $(date +%s)-s ))"; cat "$O/abl/p4c.sum" >> "$L"
rm -f "$Q10"
# 6. certificates and replay
"$B/pln_td" "$D" --cert 1e-3 1e-3 > "$O/rp/eps_product.cert"; P4C_AND=frechet "$B/pln_td" "$D" --cert 1e-3 1e-3 > "$O/rp/eps_frechet.cert"; "$B/pln_td" "$D" --cert 1e-4 1e-4 > "$O/rp/eps1e-4_product.cert"
for c in eps_product eps1e-4_product eps_frechet; do log "cert $c answers $(grep -c '^A' "$O/rp/$c.cert") pruned $(awk '$1=="A" && $6>0' "$O/rp/$c.cert" | wc -l) node records $(grep -c '^N' "$O/rp/$c.cert")"; done
s=$(date +%s); python3 "$RP" "$D" "$O/rp/eps_product.cert" "$O/rp/eps1e-4_product.cert" "$O/rp/eps_frechet.cert" > "$O/rp/replay.out"; log "replay rc=$? s=$(( $(date +%s)-s ))"; grep '^SUMMARY' "$O/rp/replay.out" >> "$L"
python3 "$H/p4d_seeds.py" "$O/rp/eps_product.cert" "$O/seeds" > /dev/null
python3 "$RP" "$D" $(cut -f1 "$O/seeds/expected.tsv" | sed "s|^|$O/seeds/|;s|$|.cert|") > "$O/seeds/replay.out"
python3 - "$O/seeds" >> "$L" <<'EOF'
import sys
d = sys.argv[1]; exp = [l.split('\t') for l in open(d + '/expected.tsv').read().split('\n') if l]
got = [l.split()[3] if l.startswith('REJECT') else 'ACCEPT' for l in open(d + '/replay.out') if l.startswith(('REJECT', 'ACCEPT'))]
ok = sum(1 for (n, e), g in zip(exp, got) if e == g); print('seeds %d/%d with the expected verdict: %s' % (ok, len(exp), ' '.join('%s=%s' % (n, g) for (n, e), g in zip(exp, got))))
EOF
gzip -f "$O"/rp/*.cert
log "P4D_SCALE_DONE $(date -u +%FT%TZ)"
