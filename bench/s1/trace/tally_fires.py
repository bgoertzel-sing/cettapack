import glob,os,re,json,collections,sys
# usage: python3 tally_fires.py [RUNDIR ...]  (default: the S1 trace dirs out/s1tr2 out/s1tr3)
DIRS=sys.argv[1:] or ['out/s1tr2','out/s1tr3']
rx=re.compile(r'^\(cpu-fire ([^\s()]+)')
out={}
for d in DIRS:
    for f in sorted(glob.glob(d+'/*/*.r1.stdout')):
        w=os.path.basename(os.path.dirname(f)); n=os.path.basename(f).split('.r1.')[0]
        c=collections.Counter()
        for line in open(f,errors='replace'):
            m=rx.match(line)
            if m: c[m.group(1)]+=1
        out[w+'/'+n]=dict(sorted(c.items()))
tot=collections.Counter()
for v in out.values(): tot.update(v)
json.dump({'schema':'pln-s1.fire-counts.v1','trace_rev':'53c15e5ad2f750d7ac9fc3e5a3ed29b052b7754d','base_chainer_rev':'b0e24f9b9d7106ccabf51917f1703abf3ab8c570','runs':out,'total':dict(tot)},open('fire_counts_s1.json','w'),indent=1)
for k,v in out.items(): print(k,sum(v.values()),' '.join('%s=%d'%(a,b) for a,b in v.items()))
print('TOTAL',sum(tot.values()),dict(tot.most_common()))
