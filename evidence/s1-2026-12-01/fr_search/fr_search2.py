import re,itertools
F='out/s1tr5/w1-examples/flyingraven.r1.stdout'
T=(0.9636833710184354,0.902011854694304)
mn=min; mx=max
def iclip(s): return mx(0.000001, mn(0.999999, s))
def c2n(c): return (c*800)/(1-mn(c,0.9999))
def ivar(s,c): cs=iclip(s); return (cs*(1.0-cs))/(c2n(c)+1.0)
def cfv(s,V):
    if V<=0.0: return 0.9999
    cs=iclip(s); mv=cs*(1.0-cs); v=mn(V,mv); nB=mv/v-1.0; return mx(0.000001, nB/(nB+800.0))
def MP(a,p,n):
    as_,ac=a; bsa,bca=p; bsn,bcn=n
    Va=ivar(bsa,bca); Vna=ivar(bsn,bcn); Vz=ivar(as_,ac)
    sB=(bsa*as_)+(bsn*(1.0-as_))
    VarsB=((as_*as_)*Va)+((((1.0-as_)*(1.0-as_))*Vna)+((((bsa-bsn)*(bsa-bsn))*Vz)+(Vz*(Va+Vna))))
    return (sB,cfv(sB,VarsB))
def mg(a,b):
    n1=c2n(a[1]); n2=c2n(b[1]); c=n1+n2
    return (((a[0]*n1)+(b[0]*n2))/c, c/(c+800))
V=set(); O=[]
for l in open(F,errors='replace'):
    if not (l.startswith('(cpu-fire') or l.startswith('(fold-fire')): continue
    xs=[(float(s),float(c)) for s,c in re.findall(r'STV ([0-9.e-]+) ([0-9.e-]+)',l)]
    V.update(xs)
    if 'CTVModusPonensFormula' in l and len(xs)==3: o=MP(*xs); O.append(o); V.add(o)
W=sorted(set(V)|{(1-s,c) for s,c in V})
print('values',len(V),'mp outs',len(O))
hits=0
for a in W:
    for b in W:
        if a[1]<b[1]: continue
        r=mg(a,b)
        if abs(r[0]-T[0])<1e-7 and abs(r[1]-T[1])<1e-7: print('HIT2' if r==T else 'NEAR2',a,b,r); hits+=1
for o in W:
    if abs(o[0]-T[0])<1e-7 and abs(o[1]-T[1])<1e-7: print('DIRECT',o)
print('pair hits',hits)
