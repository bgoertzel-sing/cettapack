import sys,re,collections; sys.path.insert(0,'kernel'); import pln_ref as p
src=open('wt/build/s0/image-base/examples/s0_w2_wmtm.metta').read()
st=[(n,a,b,float(s),float(c)) for n,a,b,s,c in re.findall(r'\(: (\w+) \(Inheritance (\w+) (\w+)\) \(STV ([0-9.]+) ([0-9.]+)\)\)\)',src)]
atoms=set(x for _,a,b,_,_ in st for x in (a,b)); NS=len(set(a for _,a,_,_,_ in st)); NA=len(atoms)
def mkprior(model,goal=None):
    def prior(X):
        if model=="default" or X==goal: return (1.0/NA,1e-6)
        acc=(0.0,0.0)
        for _,a,b,s,c in st:
            if b==X and (model=='all' or a.startswith('c_')): acc=p.wbr_acc(acc,(1.0/NS,1.0),(s,c))
        ev=None if acc[1]<=0 else (acc[0]/acc[1],min(1.0,acc[1]))
        return p.base_rate_with_prior((1.0/NA,1e-6),ev)
    return prior
out=collections.defaultdict(list)
for n,a,b,s,c in st: out[a].append((n,b,s,c))
def paths(x,X,seen):
    if x==X: yield []; return
    for n,b,s,c in out[x]:
        if b not in seen:
            for r in paths(b,X,seen|{b}): yield [(n,x,b,s,c)]+r
GO=len(sys.argv)>1
Q=re.findall(r'\(query 100 wmtmKb \(: \$prf \(Inheritance (\w+) (\w+)\) \$tv\)\)',src)
R=open('out/ref/w2-wmtm/s0_w2_wmtm.r1.stdout').read().splitlines()[265:279]
N=r'([-0-9.eE]+)'
for qi,((e,X),line) in enumerate(zip(Q,R)):
    ref=re.findall(r'\(STV '+N+' '+N+r'\)',line); ref=tuple(map(float,ref[-1])) if ref else None
    print('Q%d %s->%s ref=%s'%(qi,e,X,ref))
    for model in ('concept','all','default'):
        pr=mkprior(model,X if GO else None); res=[]
        for P in paths(e,X,{e}):
            a=(1.0,1.0)
            for n,x,y,s,c in P: a=p.MPany(a,p.ImplCTV(pr(x),pr(y),(s,c)))
            res.append((a,'>'.join(t[0] for t in P)))
        hit=[r for r in res if ref and r[0]==ref]
        print('   %-7s paths=%d exact=%d %s'%(model,len(res),len(hit),(hit[0][1] if hit else (('closest d=%.3g'%min(abs(r[0][1]-ref[1])+abs(r[0][0]-ref[0]) for r in res)) if res and ref else ''))))
