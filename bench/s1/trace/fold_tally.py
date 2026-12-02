import re,glob,os,collections
rows=collections.Counter()
import sys
# usage: python3 fold_tally.py [RUNDIR]  (one dir holding w1-examples/ w2-wmtm/ w3-benchgen/;
# default: the S1 evidence layout, w1+w3 from out/s1tr5, w2 from out/s1tr4)
if len(sys.argv)>1:
    D=sys.argv[1]; files=sorted(glob.glob(D+'/w1-examples/*.r1.stdout'))+sorted(glob.glob(D+'/w2-wmtm/*.r1.stdout'))+sorted(glob.glob(D+'/w3-benchgen/*.r1.stdout'))
else:
    files=sorted(glob.glob('out/s1tr5/w1-examples/*.r1.stdout'))+sorted(glob.glob('out/s1tr4/w2-wmtm/*.r1.stdout'))+sorted(glob.glob('out/s1tr5/w3-benchgen/*.r1.stdout'))
for f in files:
    w=f.split('/')[-2]; n=os.path.basename(f).split('.r1.')[0]
    for l in open(f,errors='replace'):
        if not l.startswith('(fold-fire '): continue
        b=l[len('(fold-fire '):]
        m=re.match(r'\(([A-Za-z-]+) [^()]*\) (.*)\)\s*$',b) or re.match(r'([A-Za-z-]+) (.*)\)\s*$',b)
        k=m.group(1) if m else 'UNPARSED'; r=m.group(2).strip() if m else ''
        rows[(w,n,k,'no-evidence' if r=='no-evidence' else 'tv')]+=1
with open('fold_counts_v4.tsv','w') as o:
    for (w,n,k,v),c in sorted(rows.items()): o.write('%s\t%s\t%s\t%s\t%d\n'%(w,n,k,v,c))
t=collections.Counter(); W=collections.Counter()
for (w,n,k,v),c in rows.items(): t[(k,v,w)]+=c; W[w]+=c
for (k,v,w),c in sorted(t.items()): print(w,k,v,c)
print(dict(W))
