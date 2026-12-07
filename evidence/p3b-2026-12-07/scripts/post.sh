#!/bin/sh
# p3b post-chain analyses (after CHAIN_DONE). Timed step (checker timing) under the bench lock.
. /home/openclaw/research-agent/projects/cettapack/scratch/p3b/env.sh
L=$D/post.log; C=$W/bench/sc1/cert; REG=$W/bench/sc1/contracts/registry.txt
echo "post start $(date -u +%FT%TZ) head=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l)" > $L
# ---- router contexts of every certificate the runs wrote (suite: suite_x snapshot; 1a: acc_x snapshot)
: > $D/router_ctx.list; : > $D/timing.list
for d in $D/e2e_rep1/*/; do s=$(basename $d); n=e2e_$s; [ -f $d/o/$n.key ] || continue; K=$d/ccache/$(cat $d/o/$n.key); [ -f $K/cert.json ] || continue
  X=$D/img/examples; SX=$D/suite_x; TV=$D/img/tv_formulas.metta
  printf '%s\t--entry %s --registry %s --tvlib %s --override %s --replay %s --served-out %s\n' $K/cert.json $K $REG $TV $X/$n.decl $SX/acc_$n.replay.metta $d/o/$n.cold.out >> $D/router_ctx.list
  CAPF=$d/o/$n.capture.out; if [ -f $d/o/$n.rbmode ]; then CAPF=$d/o/$n.synth.out; grep -q "^REBUILD $n result=ok" $d/o/$n.vlog 2>/dev/null && CAPF=$d/o/$n.rcap.out; fi
  printf '%s\t--tcert %s --registry %s --override %s --tvlib %s --entry %s --program %s --replay %s --served-out %s --capture %s --qprefix %s --name %s --answers native --out /tmp/p3b_timing_%s.cert.json\t%s --entry %s --registry %s --tvlib %s --override %s --replay %s --served-out %s\n' \
    $n $P3A_TCERT $REG $X/$n.decl $TV $K $X/$n.metta $SX/acc_$n.replay.metta $d/o/$n.cold.out $CAPF $SX/acc_$n $n $n $K/cert.json $K $REG $TV $X/$n.decl $SX/acc_$n.replay.metta $d/o/$n.cold.out >> $D/timing.list; done
for kf in $D/acc_rep1/o/*.key; do n=$(basename $kf .key); K=$D/acc_rep1/ccache/$(cat $kf); [ -f $K/cert.json ] || continue; X=$D/img_acc/examples; SX=$D/acc_x; TV=$D/img_acc/tv_formulas.metta; o=$D/acc_rep1/o
  printf '%s\t--entry %s --registry %s --tvlib %s --override %s --replay %s --served-out %s\n' $K/cert.json $K $REG $TV $X/$n.decl $SX/acc_$n.replay.metta $o/$n.cold.out >> $D/router_ctx.list
  CAPF=$o/$n.capture.out; if [ -f $o/$n.rbmode ]; then CAPF=$o/$n.synth.out; grep -q "^REBUILD $n result=ok" $o/$n.vlog 2>/dev/null && CAPF=$o/$n.rcap.out; fi
  printf '1a_%s\t--tcert %s --registry %s --override %s --tvlib %s --entry %s --program %s --replay %s --served-out %s --capture %s --qprefix %s --name %s --answers native --out /tmp/p3b_timing_1a_%s.cert.json\t%s --entry %s --registry %s --tvlib %s --override %s --replay %s --served-out %s\n' \
    $n $P3A_TCERT $REG $X/$n.decl $TV $K $X/$n.metta $SX/acc_$n.replay.metta $o/$n.cold.out $CAPF $SX/acc_$n $n $n $K/cert.json $K $REG $TV $X/$n.decl $SX/acc_$n.replay.metta $o/$n.cold.out >> $D/timing.list; done
echo "router certificates: $(wc -l < $D/router_ctx.list)" >> $L
# ---- acceptance 2: references in the router run (every certificate the router wrote, accepted or not)
python3 - $D/router_ctx.list > $D/refs_census.out <<'EOF'
import json, sys
tot = na = miss_s = miss_c = 0; packs_missing = []
for l in open(sys.argv[1]):
    cp = l.split('\t')[0]; c = json.load(open(cp)); tot += 1; m = 0
    for a in c['answers']:
        if a['empty']: continue
        na += 1; s, ch = 'served' in a, 'chainer' in a; miss_s += not s; miss_c += not ch; m += (not s) or (not ch)
    if m: packs_missing.append(c['pack']['name'])
print('REFS_CENSUS certificates=%d nonempty_answers=%d missing_served=%d missing_chainer=%d certificates_without_both=%d %s' % (tot, na, miss_s, miss_c, len(packs_missing), packs_missing))
EOF
echo "$(cat $D/refs_census.out)" >> $L
grep -h '^P3A_CERT' $D/e2e_rep1/*/o/*.vlog $D/acc_rep1/o/*.vlog 2>/dev/null > $D/router_p3a_lines.txt
echo "router P3A_CERT lines: $(grep -c '^P3A_CERT ' $D/router_p3a_lines.txt) accept=$(grep -c '^P3A_CERT .*replay=ACCEPT' $D/router_p3a_lines.txt) reject=$(grep -c '^P3A_CERT_REJECT' $D/router_p3a_lines.txt) via_checkd_emit=$(grep -c 'P3A_EMIT ok.*via=checkd' $D/router_p3a_lines.txt) via_checkd_replay=$(grep -c 'P3A_REPLAY.*via=checkd' $D/router_p3a_lines.txt) via_process=$(grep -c 'via=process' $D/router_p3a_lines.txt)" >> $L
# ---- independent re-check of every router certificate in its router context (fresh processes), this head and 22aaa93
git -C $W show 22aaa93:bench/sc1/cert/p3a_replay.py > $D/p3a_replay_22aaa93.py
while IFS="$(printf '\t')" read c a; do echo "$(python3 $C/p3a_replay.py $c $a) | $(python3 $D/p3a_replay_22aaa93.py $c $a)"; done < $D/router_ctx.list > $D/recheck.out
echo "recheck: head ACCEPT $(grep -c '^P3A_REPLAY ACCEPT' $D/recheck.out)/$(wc -l < $D/recheck.out); 22aaa93 ACCEPT $(grep -c '| P3A_REPLAY ACCEPT' $D/recheck.out); covered queries $(grep -o '^P3A_REPLAY ACCEPT [^|]*covered=[0-9]*' $D/recheck.out | sed 's/.*covered=//' | paste -sd+ | bc)" >> $L
# ---- acceptance 1: coverage drops (review's 3 + 10 own) on the suite certificates, then 10 more on the 1a certificates
grep '/e2e_rep1/' $D/router_ctx.list > $D/suite_ctx.list; grep '/acc_rep1/' $D/router_ctx.list > $D/acc_ctx.list
rm -rf $D/covseeds; python3 $C/p3b_coverage_seeds.py $D/suite_ctx.list $D/covseeds > $D/covseeds.out 2>&1; echo "covseeds rc=$? $(tail -1 $D/covseeds.out)" >> $L
python3 - $D/acc_ctx.list $D/covseeds_1a > $D/covseeds_1a.out 2>&1 <<'EOF'
import sys, os, json, shlex, subprocess
sys.path.insert(0, '/home/openclaw/research-agent/projects/cettapack/wt/p3b/bench/sc1/cert'); import p3b_coverage_seeds as S
rows = [l.rstrip('\n').split('\t') for l in open(sys.argv[1]) if l.strip()]; out = sys.argv[2]; os.makedirs(out, exist_ok=True); ok = n = 0
for cp, args in rows:
    c = json.load(open(cp)); qs = S.queries(c)
    for kind, pick in (('one', qs[:1]), ('all', qs)):
        if not pick or (kind == 'all' and len(qs) < 2): continue
        d, k = S.drop(c, pick); sp = os.path.join(out, '%s_%s.cert.json' % (c['pack']['name'], kind)); open(sp, 'w').write(S.canon(d) + '\n')
        v = S.replay(sp, args, None); n += 1; ok += 'reason=COVERAGE_MISSING' in v; print('COVSEED_1A %s drop %s q%s | %s' % (c['pack']['name'], kind, pick, v[:160]))
print('COVSEED_1A_VERDICT seeds=%d rejected_coverage=%d' % (n, ok))
EOF
echo "covseeds 1a: $(tail -1 $D/covseeds_1a.out)" >> $L
# the same drops under P3A's replayer (c72bc56): accepted there (the gap the review found)
git -C $W show c72bc56:bench/sc1/cert/p3a_replay.py > $D/p3a_replay_c72bc56.py
for f in $D/covseeds/review_*.cert.json $D/covseeds/own_*.cert.json; do b=$(basename $f .cert.json); pk=$(grep "^$b	" $D/covseeds/seeds.tsv | cut -f2); a=$(grep "/$(echo $pk | sed 's/^e2e_//')/" $D/suite_ctx.list | head -1 | cut -f2); echo "$b $pk P3A-replayer: $(python3 $D/p3a_replay_c72bc56.py $f $a | cut -c1-80)"; done > $D/covseeds_p3a.out
echo "coverage drops under P3A's replayer: ACCEPT $(grep -c 'P3A-replayer: P3A_REPLAY ACCEPT' $D/covseeds_p3a.out)/$(wc -l < $D/covseeds_p3a.out)" >> $L
# ---- acceptance 2: reference drops
rm -rf $D/refseeds; python3 $C/p3b_ref_seeds.py $D/router_ctx.list $D/refseeds 10 20261209 > $D/refseeds.out 2>&1; echo "refseeds rc=$? $(tail -1 $D/refseeds.out)" >> $L
# ---- w1/w3/w4 and brag with both references and coverage; w2
rm -rf $D/w134; python3 $C/p3b_w134.py $D/w134 $D/img_acc $D/t_cc $D/t_cert $D/acc_rep1/o $P/scratch/p2h/w4/s1_w4.metta > $D/w134.out 2>&1; echo "w134 rc=$? $(tail -1 $D/w134.out)" >> $L
rm -rf $D/brag; python3 $C/p3b_brag.py $D/brag $D/img_acc $D/t_cert > $D/brag.out 2>&1; echo "brag rc=$? $(tail -1 $D/brag.out)" >> $L
k=$D/acc_rep1/ccache/$(cat $D/acc_rep1/o/s0_w2_wmtm.key); rm -rf $D/w2; python3 $C/p3b_w2.py $D/w2 $k $D/t_cert_all $D/img_acc/tv_formulas.metta > $D/w2.out 2>&1; echo "w2 rc=$? $(tail -1 $D/w2.out)" >> $L
# ---- independence: the replayer (P3A's check, unchanged imports) and the checker daemon's loaded modules
k=$(grep 'base_rate_cache' $D/router_ctx.list | head -1 | cut -f1); a=$(grep 'base_rate_cache' $D/router_ctx.list | head -1 | cut -f2)
rm -rf $D/indep; python3 $C/p3a_independence.py $C/p3a_replay.py $D/img/tv_formulas.metta $D/indep $k $a > $D/indep.out 2>&1; echo "independence rc=$? $(grep -c 'ok=True' $D/indep.out) ok lines" >> $L
T=$D/ckmod; rm -rf $T; sh $C/p3b_checkd.sh start $T > $D/ckmod.out; sh $C/p3b_checkd.sh call $T/replay $k $a >> $D/ckmod.out
for m in replay emit; do mkfifo $T/$m/mods; (echo "MODULES $T/$m/mods" > $T/$m/req.fifo &); cat $T/$m/mods >> $D/ckmod.out; done; sh $C/p3b_checkd.sh stop $T >> $D/ckmod.out
echo "checkd modules: $(grep CHECKD_MODULES $D/ckmod.out | cut -c1-300 | tr '\n' ' ')" >> $L
# ---- acceptance 3: checker time per pack, before (a process each) and after (the long-lived processes), under the lock
flock /tmp/cettapack-bench.lock python3 $C/p3b_checker_timing.py $D/timing.list $D/timing 3 > $D/timing.out 2>&1; echo "timing rc=$? $(tail -1 $D/timing.out)" >> $L
# ---- P3A's 60 seeded bad certificates and 62 null controls under this replayer (their contexts + coverage; --refs none:
#      P3A's 1a certificates predate the emitter fix 1346404)
sed -i 's#/wt/p3b-dev/#/wt/p3b/#' $D/p3a_seeds_regression.py; python3 $D/p3a_seeds_regression.py > $D/p3a_seeds_regression.out 2>&1; echo "P3A seeds under P3B replayer: $(head -1 $D/p3a_seeds_regression.out)" >> $L
# ---- the partial-stream fallback fixture (sp_fixture.sh, run by the chain): every arm's answer lines vs the plain run
python3 - $D/sp.out > $D/sp_eval.out <<'EOF'
import re, sys
arms = {}
for l in open(sys.argv[1]):
    m = re.match(r'^== (S+) ([0-9a-f]{8}) markers: (.*)$', l.rstrip('
'))
    if m: arms[m.group(1)] = (m.group(2), m.group(3).strip())
plain = arms.get('plain', ('?', ''))[0]
for t, (h, mk) in sorted(arms.items()):
    print('SP_ARM %s answers_vs_plain=%s markers=%s' % (t, 'EQ' if h == plain else 'DIFF', mk or '-'))
part = [t for t, (h, mk) in arms.items() if 'partial 1' in mk]
ok = bool(part) and all(arms[t][0] == plain for t in part)
fb = [t for t, (h, mk) in arms.items() if 'fellback' in mk]
print('SP_VERDICT partial-prefix arms=%s (all == plain: %s); full-fallback arms=%s (all == plain: %s); documented DIFF arms (P1 v3.2: hnone, old): %s' % (
    part, ok, fb, all(arms[t][0] == plain for t in fb), [t for t in ('hnone', 'old') if t in arms and arms[t][0] != plain]))
EOF
echo "partial-stream: $(tail -1 $D/sp_eval.out)" >> $L
echo POST_DONE >> $L
