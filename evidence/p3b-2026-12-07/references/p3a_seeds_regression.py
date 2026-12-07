
import sys, os, json, subprocess, glob, re
P = '/home/openclaw/research-agent/projects/cettapack'; S = P + '/scratch/p3a'
R = P + '/wt/p3b/bench/sc1/cert/p3a_replay.py'
ctx = dict(l.rstrip('\n').split('\t') for l in open(S + '/seeds.list'))
key2name = {open(k).read().strip(): os.path.basename(k)[:-4] for k in glob.glob(S + '/acc_rep1/o/*.key')}
def aug(src):
    a = ctx[src]
    if '/e2e_rep1/' in src:
        n = 'e2e_' + src.split('/e2e_rep1/')[1].split('/')[0]
        return a + ' --replay %s/suite_x/acc_%s.replay.metta' % (S, n)
    if '/acc_rep1/' in src:
        n = key2name[src.split('/ccache/')[1].split('/')[0]]
        return a + ' --replay %s/img_acc/examples/acc_%s.replay.metta' % (S, n)
    return a + ' --coverage all'
rows = [l.rstrip('\n').split('\t') for l in open(S + '/seeds/seeds.tsv')][1:]
out = []; tally = {}
for i, r in enumerate(rows):
    kind, var, src, tgt, pv, reason, verdict = r
    if kind == 'null':
        cp = src
    else:
        k = sum(1 for x in rows[:i] if x[0] == kind)
        cp = '%s/seeds/%s_%02d.cert.json' % (S, kind, k)
    p = subprocess.run([sys.executable, R, cp] + aug(src).split() + ['--refs', 'none'], capture_output=True, text=True)
    v = p.stdout.strip()
    got = 'ACCEPT' if v.startswith('P3A_REPLAY ACCEPT ') else re.search(r'reason=(\S+)', v).group(1) if 'reason=' in v else v[:60]
    want = 'ACCEPT' if kind == 'null' else reason
    ok = got == want
    tally.setdefault(kind, [0, 0]); tally[kind][0] += ok; tally[kind][1] += 1
    out.append('%s\t%s\twant=%s\tgot=%s\t%s' % (kind, os.path.basename(cp), want, got, 'OK' if ok else 'DIFF'))
open(P + '/scratch/p3b/p3a_seeds_regression.tsv', 'w').write('\n'.join(out) + '\n')
print(tally); print([o for o in out if o.endswith('DIFF')][:5])
