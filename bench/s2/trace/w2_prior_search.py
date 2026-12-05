# w2 Q1/Q4: which per-node prior model (concept / all / default 1/NA) reproduces the chainer TV exactly.
# Run from /hive/protomega/work/pln-s1 with PYTHONPATH=wt/bench/s1/kernel (uses S1 pln_ref.py, same formulas as w2_kernel_v3.py).
import sys,re,itertools; import pln_ref as p
src=open('wt/build/s0/image-base/examples/s0_w2_wmtm.metta').read()
st=[(n,a,b,float(s),float(c)) for n,a,b,s,c in re.findall(r'\(: (\w+) \(Inheritance (\w+) (\w+)\) \(STV ([0-9.]+) ([0-9.]+)\)\)\)',src)]
atoms=set(x for _,a,b,_,_ in st for x in (a,b)); NS=len(set(a for _,a,_,_,_ in st)); NA=len(atoms)
def prior(model,X):
    if model=='default': return (1.0/NA,1e-6)
    acc=(0.0,0.0)
    for _,a,b,s,c in st:
        if b==X and (model=='all' or a.startswith('c_')): acc=p.wbr_acc(acc,(1.0/NS,1.0),(s,c))
    ev=None if acc[1]<=0 else (acc[0]/acc[1],min(1.0,acc[1]))
    return p.base_rate_with_prior((1.0/NA,1e-6),ev)
out={}
for n,a,b,s,c in st: out.setdefault(a,[]).append((n,b,s,c))
def paths(x,X,seen):
    if x==X: yield []; return
    for n,b,s,c in out.get(x,[]):
        if b not in seen:
            for r in paths(b,X,seen|{b}): yield [(n,x,b,s,c)]+r
Q=re.findall(r'\(query 100 wmtmKb \(: \$prf \(Inheritance (\w+) (\w+)\) \$tv\)\)',src)
R=open('out/ref/w2-wmtm/s0_w2_wmtm.r1.stdout').read().splitlines()[265:279]
N=r'([-0-9.eE]+)'
for qi in (1,4):
    (e,X),line=Q[qi],R[qi]; ref=tuple(map(float,re.findall(r'\(STV '+N+' '+N+r'\)',line)[-1]))
    print('Q%d %s->%s ref=%r NA=%d 1/NA=%r'%(qi,e,X,ref,NA,1.0/NA))
    for P in paths(e,X,{e}):
        nodes=[P[0][1]]+[t[2] for t in P]; print('  path',' > '.join(t[0] for t in P),'nodes',nodes)
        for nd in nodes: print('    prior',nd,{m:prior(m,nd) for m in ('concept','all','default')})
        best=[]
        for combo in itertools.product(('concept','all','default'),repeat=len(nodes)):
            M=dict(zip(nodes,combo)); a=(1.0,1.0)
            for n,x,y,s,c in P: a=p.MPany(a,p.ImplCTV(prior(M[x],x),prior(M[y],y),(s,c)))
            d=abs(a[0]-ref[0])+abs(a[1]-ref[1]); best.append((d,combo,a))
        best.sort()
        for d,combo,a in best[:5]: print('    d=%.3g'%d,dict(zip(nodes,combo)),a,'EXACT' if d==0 else '')
