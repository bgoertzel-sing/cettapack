# SUPERSEDED (review 1): t_cc sig now prints sigcache.py-style JSON with the full key; use cmp_key.sh and canary_key.sh.
cd /hive/protomega2/work/tmp/scp1/cx; export PATH=/hive/protomega2/work/toolchain/env/bin:$PATH
gcc -O2 -ffp-contract=off -Wall -o t_cc t_cc.c cpx_cache.c cpx_exp.c cpx_term.c cpx_util.c -lm 2>&1 | grep -E "error" | head
SC=/hive/protomega2/work/cettapack/bench/sc1/sigcache.py; EXP=/hive/protomega2/work/cettapack/bench/s1/kernel/export_kb3.py
for f in ../s0/s0_w2_wmtm.metta ../s0/s0_w3_benchgen.metta ../img/examples/smokes.metta ../img/examples/toothbrush.metta ../inv/e03.metta; do
 c=$(./t_cc sig $f | cut -d' ' -f1,2); p=$(python3 $SC $f --exporter $EXP --kernel $EXP --sig-only | python3 -c "import json,sys;d=json.load(sys.stdin);print(d['components']['kb'],d['dyn'])")
 [ "$c" = "$p" ] && echo "SIG_EQ $f" || echo "SIG_DIFF $f c=$c p=$p"; done
rm -rf cc_cache; ./t_cc cc ../s0/s0_w2_wmtm.metta cc_cache; ./t_cc cc ../s0/s0_w2_wmtm.metta cc_cache
K=$(ls cc_cache | head -1); cmp cc_cache/$K/kb.dag o/s0_w2_wmtm.py.dag && cmp cc_cache/$K/kb.map o/s0_w2_wmtm.py.map && echo CACHE_BYTE_EQ
CETTAPACK_KERNEL_ID=rebuilt ./t_cc cc ../s0/s0_w2_wmtm.metta cc_cache
echo CC_DONE
