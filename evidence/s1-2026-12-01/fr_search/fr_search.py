import re
F='out/s1tr5/w1-examples/flyingraven.r1.stdout'
T=(0.9636833710184354,0.902011854694304)
L=[l for l in open(F,errors='replace') if l.startswith('(cpu-fire') or l.startswith('(fold-fire')]
V=set()
for l in L:
    for s,c in re.findall(r'STV ([0-9.e-]+) ([0-9.e-]+)',l): V.add((float(s),float(c)))
def c2n(c): return (c*800)/(1-min(c,0.9999))
def mg(a,b):
    n1=c2n(a[1]); n2=c2n(b[1]); c=n1+n2
    return (((a[0]*n1)+(b[0]*n2))/c, c/(c+800))
W=set(V)|{(1-s,c) for s,c in V}
W=sorted(W); hits=0
for a in W:
    for b in W:
        if a[1]<b[1]: continue
        r=mg(a,b)
        if abs(r[0]-T[0])<1e-9 and abs(r[1]-T[1])<1e-9:
            print('HIT' if r==T else 'NEAR',a,b,r); hits+=1
print('values',len(V),'hits',hits)
