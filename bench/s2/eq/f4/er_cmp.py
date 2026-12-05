import re
P='/hive/protomega/work/pln-s2/tmp/'
def last(l):
    m=re.findall(r'\(STV ([0-9.eE+-]+) ([0-9.eE+-]+)\)',l); return tuple(map(float,m[-1])) if m else None
def stmt(l):
    return l.split(' (STV')[0][-90:]
nat=[l for l in open(P+'t4/er_routes.txt')]
L=open(P+'t3p/existential_residual.chainer.r1.out').read().splitlines()
ch=[L[i-1] for i in (122,124,125,129,130)]
eq=0
for i,(a,b) in enumerate(zip(nat,ch)):
    x,y=last(a),last(b); e=(x==y); eq+=e
    print(i,'EQ' if e else 'DIFF',x,y)
print('native==chainer',eq,'of',len(ch))
