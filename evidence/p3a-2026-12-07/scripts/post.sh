#!/bin/sh
# p3a post-chain analyses (after CHAIN_DONE). Timed steps (answer path, profile) under the bench lock.
. /home/openclaw/research-agent/projects/cettapack/scratch/p3a/env.sh
L=$D/post.log; C=$W/bench/sc1/cert; REG=$W/bench/sc1/contracts/registry.txt; TV=$D/img/tv_formulas.metta
echo "post start $(date -u +%FT%TZ) head=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l)" > $L
# acceptance 1: served suite ids
python3 $C/p3a_served_certs.py $D/e2e_rep1 $D/e2e_rep1.served.tsv $P/scratch/p2b/ref $REG $TV $D/img $D/e2e_rep1.certs.tsv > $D/e2e_rep1.certs.out 2>&1; echo "served_certs rc=$? $(head -1 $D/e2e_rep1.certs.out)" >> $L
# acceptance 1: w1/w3/w4 (w1 references: the 1a run's plain outputs) and brag
echo "w4 program sha256 $(sha256sum $P/scratch/p2h/w4/s1_w4.metta | cut -c1-16)" >> $L
rm -rf $D/w134; python3 $C/p3a_w134.py $D/w134 $D/img_acc $D/t_cc $D/t_cert $D/acc_rep1/o $P/scratch/p2h/w4/s1_w4.metta > $D/w134.out 2>&1; echo "w134 rc=$? $(tail -1 $D/w134.out)" >> $L
rm -rf $D/brag; python3 $C/p3a_brag.py $D/brag $D/img_acc $D/t_cert > $D/brag.out 2>&1; echo "brag rc=$? $(tail -1 $D/brag.out)" >> $L
# seeds: every certificate the runs wrote, in its own context
: > $D/seeds.list
for d in $D/e2e_rep1/*/; do s=$(basename $d); n=e2e_$s; [ -f $d/o/$n.key ] || continue; k=$d/ccache/$(cat $d/o/$n.key); [ -f $k/cert.json ] || continue
  printf '%s\t--entry %s --registry %s --tvlib %s --override %s\n' $k/cert.json $k $REG $TV $D/img/examples/$n.decl >> $D/seeds.list; done
for kf in $D/acc_rep1/o/*.key; do n=$(basename $kf .key); k=$D/acc_rep1/ccache/$(cat $kf); [ -f $k/cert.json ] || continue
  printf '%s\t--entry %s --registry %s --tvlib %s --override %s\n' $k/cert.json $k $REG $D/img_acc/tv_formulas.metta $D/img_acc/examples/$n.decl >> $D/seeds.list; done
for c in $D/w134/*.cert.json; do e=$(python3 -c "import json,sys; print(json.load(open('$c'))['pack']['signature']['sig'])"); k=$(ls -d $D/w134/ccache/*/ | while read x; do grep -q "\"sig\": \"$e\"" $x/manifest.json && echo $x; done | head -1)
  printf '%s\t--entry %s --registry %s --tvlib %s\n' $c $k $REG $D/img_acc/tv_formulas.metta >> $D/seeds.list; done
printf '%s\t--dag %s --map %s --registry %s --tvlib %s --manifest %s\n' $D/brag/brag.cert.json $W/bench/s2/eq/f2/r1u.dag $W/bench/s2/eq/f2/r1u.map $REG $D/img_acc/tv_formulas.metta $D/brag/manifest.json >> $D/seeds.list
echo "seeds list: $(wc -l < $D/seeds.list) certificates" >> $L
rm -rf $D/seeds; python3 $C/p3a_seed.py $D/seeds.list $D/seeds 10 20261207 > $D/seeds.out 2>&1; echo "seeds rc=$? $(grep SEED_VERDICT $D/seeds.out)" >> $L
# the P9/KB order rule alone (standalone, no DAG): every permuted F fold among the seeds
python3 - > $D/seeds_standalone.out 2>&1 <<EOF
import subprocess, sys
rows = [l.rstrip('\n').split('\t') for l in open('$D/seeds/seeds.tsv')][1:]
for i, r in enumerate([r for r in rows if r[0] == 'fold_perm']):
    p = subprocess.run([sys.executable, '$C/p3a_replay.py', '$D/seeds/fold_perm_%02d.cert.json' % i, '--standalone'], capture_output=True, text=True)
    print('fold_perm_%02d op=%s permuted_value=%s standalone: %s' % (i, r[1], r[4], p.stdout.strip()[:160]))
EOF
echo "standalone fold_perm: $(grep -c 'REJECT reason=FOLD_ORDER' $D/seeds_standalone.out) FOLD_ORDER of $(grep -c . $D/seeds_standalone.out)" >> $L
# empty pack
sh $C/p3a_empty_pack.sh $D/empty_pack $D/img_acc $D/t_cc $P/scratch/p2h/t_cc $D/t_cert > $D/empty_pack.out 2>&1; echo "empty_pack rc=$?" >> $L
# census over the runs' packs (vacuous only on empty packs)
python3 $W/bench/sc1/contracts/p2h_census.py --registry $REG --m1 $W/packs --tsv $D/census.tsv $D/e2e_rep1 $D/acc_rep1 $D/fx $D/empty_pack > $D/census.out 2>&1; echo "census rc=$? $(tail -1 $D/census.out)" >> $L
# independence (on a certificate with P9 folds, in its router context)
k=$(sed -n '/e2e_base_rate_cache/p;/base_rate_cache\/ccache/p' $D/seeds.list | head -1 | cut -f1); a=$(sed -n '/base_rate_cache\/ccache/p' $D/seeds.list | head -1 | cut -f2)
rm -rf $D/indep; python3 $C/p3a_independence.py $C/p3a_replay.py $TV $D/indep $k $a > $D/indep.out 2>&1; echo "independence rc=$?" >> $L
# Vs table
python3 $C/p3a_vs_table.py $D/e2e_rep1 $D/acc_rep1 > $D/vs.md 2>&1; echo "vs: $(grep VS_SUMMARY $D/vs.md)" >> $L
# answer path (timed) and profile (timed), under the bench lock
ST="direct base_rate_cache deductionrevision existential_residual test frontier_pooling py_acceptance_s10_t2 smokes"; NS=""; for s in $ST; do NS="$NS e2e_$s"; done
flock /tmp/cettapack-bench.lock env IMG=$D/img python3 $C/p3a_answerpath.py $D/answerpath 3 20 $NS > $D/answerpath.out 2>&1; echo "answerpath rc=$? $(grep PAIRED_DIFF $D/answerpath.out)" >> $L
: > $D/profile.list
for line in $(sed -n 's/\t.*//p' $D/seeds.list | grep -n . | cut -d: -f1); do :; done
python3 - > $D/profile.list <<EOF
import os
for l in open('$D/seeds.list'):
    cp, args = l.rstrip('\n').split('\t')
    a = args.split(); name = os.path.basename(cp) if not cp.endswith('/cert.json') else os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(cp)))) + '/' + os.path.basename(os.path.dirname(cp))[:8]
    if 'brag' in cp: continue
    if '--entry' not in a: continue
    entry = a[a.index('--entry') + 1]; reg = a[a.index('--registry') + 1]; tv = a[a.index('--tvlib') + 1]
    man = open(os.path.join(entry, 'manifest.json')).read(); import json; prog = json.loads(man).get('program', '')
    out = '/tmp/p3a_profile_%d.cert.json' % abs(hash(cp))
    print('%s\t--tcert $D/t_cert --registry %s --tvlib %s --entry %s --program %s --out %s\t%s --entry %s --registry %s --tvlib %s' % (name, reg, tv, entry, prog, out, out, entry, reg, tv))
EOF
flock /tmp/cettapack-bench.lock python3 $C/p3a_profile.py $D/profile.tsv 3 $D/profile.list > $D/profile.out 2>&1; echo "profile rc=$? $(tail -1 $D/profile.out | cut -c1-300)" >> $L
echo POST_DONE >> $L
