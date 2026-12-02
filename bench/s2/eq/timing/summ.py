import sys,statistics as st,collections as C
O='/hive/protomega/work/pln-s2/tmp/t3p'
T=C.defaultdict(list); R=C.defaultdict(list); B=C.defaultdict(list)
for l in open(O+'/times.tsv'):
    r,n,a,rc,ms=l.split('\t'); T[(n,a)].append(int(ms)); R[(n,a)].append(rc)
for l in open(O+'/build.tsv'):
    r,n,ms,rcs,q=l.rstrip('\n').split('\t'); B[n].append(int(ms))
names=sorted(set(n for n,a in T))
print('%-42s %9s %9s %9s %7s %7s rcs'%('workload','chainer','kern','build','x','x+bld'))
sc=sk=sb=0
for n in names:
    c=T.get((n,'chainer'),[]); k=T.get((n,'kern'),[]); b=B.get(n,[])
    if not c or not k: continue
    mc,mk=st.median(c),st.median(k); mb=st.median(b) if b else 0
    sc+=mc; sk+=mk; sb+=mb
    print('%-42s %9.0f %9.0f %9.0f %7.2f %7.2f %s/%s n=%d'%(n,mc,mk,mb,mc/mk,mc/(mk+mb),','.join(R[(n,'chainer')]),','.join(R[(n,'kern')]),len(c)))
if sk: print('SUM medians ms: chainer %.0f kern %.0f build %.0f -> %.2fx, %.2fx incl build'%(sc,sk,sb,sc/sk,sc/(sk+sb)))
