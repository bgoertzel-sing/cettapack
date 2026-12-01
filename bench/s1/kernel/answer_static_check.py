import sys,re,collections; sys.path.insert(0,'kernel'); import pln_ref as p
src=open('wt/build/s0/image-base/examples/s0_w2_wmtm.metta').read()
st=[(a,b,float(s),float(c)) for a,b,s,c in re.findall(r'\(Inheritance (\w+) (\w+)\) \(STV ([0-9.]+) ([0-9.]+)\)\)\)',src)]
atoms=set(x for a,b,_,_ in st for x in (a,b)); NS=len(set(a for a,_,_,_ in st)); NA=len(atoms)
def prior(X):
    acc=(0.0,0.0)
    for a,b,s,c in st:
        if b==X: acc=p.wbr_acc(acc,(1.0/NS,1.0),(s,c))
    ev=None if acc[1]<=0 else (acc[0]/acc[1],min(1.0,acc[1]))
    return p.base_rate_with_prior((1.0/NA,1e-6),ev)
ps=set(prior(X) for X in atoms)
f='out/s1tr6/w2-wmtm/s0_w2_wmtm.r1.stdout'; N=r'([-0-9.eE]+)'; S=re.compile(r'\(STV '+N+' '+N+r'\)')
prod={}; cur=None; i=0
for l in open(f,errors='replace'):
    i+=1
    if l.startswith('(cpu-fire '):
        m=re.match(r'\(cpu-fire (\S+) (.*)\)$',l.rstrip()); cur=(m.group(1),[tuple(map(float,x)) for x in S.findall(m.group(2))],i)
    elif l.startswith('(cpu-out ') and cur:
        for t in S.findall(l): prod.setdefault(tuple(map(float,t)),cur)
    elif l.startswith('(fold-fire '):
        t=S.findall(l)
        if t: prod.setdefault(tuple(map(float,t[-1])),('fold',[],i))
ans=[tuple(map(float,S.findall(l)[-1])) for l in open(f,errors='replace') if l.startswith('((:')]
for k,a in enumerate(ans):
    folds=set(); stack=[a]; seen=set()
    while stack:
        tv=stack.pop()
        if tv in seen: continue
        seen.add(tv); pr=prod.get(tv)
        if pr is None: continue
        if pr[0]=='fold': folds.add(tv); continue
        stack.extend(x for x in pr[1] if x!=tv)
    bad=[x for x in folds if x not in ps]
    print('ans%d'%k,'(%.6g,%.6g)'%a,'folds',len(folds),'nonstatic',bad)
