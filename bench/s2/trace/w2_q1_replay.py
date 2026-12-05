#!/usr/bin/env python3
# w2 Q1 last step replay: ImplicationCTVFormula (out6/w2.stdout L62) -> CTVModusPonensFormula (L64), PeTTaChainer tv_formulas.
def c2n(c): return (c*800)/(1-min(c,0.9999))
def iclip(s): return max(0.000001, min(0.999999, s))
def ivar(s,c): cs=iclip(s); return (cs*(1.0-cs))/(c2n(c)+1.0)
def iconf(s,V):
    if V <= 0.0: return 0.9999
    cs=iclip(s); mv=cs*(1.0-cs); v=min(V,mv); nB=(mv/v)-1.0
    return max(0.000001, nB/(nB+800.0))
def mp(a, pos, neg):
    (as_,ac),(ba,bca),(bn,bcn)=a,pos,neg
    Va=ivar(ba,bca); Vna=ivar(bn,bcn); Vz=ivar(as_,ac)
    sB=(ba*as_)+(bn*(1.0-as_))
    VarsB=((as_*as_)*Va)+((((1.0-as_)*(1.0-as_))*Vna)+((((ba-bn)*(ba-bn))*Vz)+(Vz*(Va+Vna))))
    return ((ba*as_)+(bn*(1-as_)), iconf(sB,VarsB))
def negs(sa,sb,sba): return sb if sa>=1.0 else max(0.0,min(1.0,(sb-(sa*sba))/(1.0-sa)))
def implctv(a,b,r): return (r, (negs(a[0],b[0],r[0]), 0.25*min(a[1],min(b[1],r[1]))))
A=(0.9999342699485768,0.01475506907015676); R=(1.0,0.9); IN=(0.9999705729689781,0.001584047232702654)
REF=(0.9999705729689781,0.001584014126279703)
for nm,soil in (('chainer prior (1/64,1e-6)',(0.015625,1.0e-06)),('refined static fold',(0.9999676260323698,0.029509138575679505))):
    pos,neg=implctv(A,soil,R); r=mp(IN,pos,neg)
    print(nm,'neg',repr(neg),'Q1',repr(r),'EXACT' if r==REF else 'diff s=%.3g c=%.3g'%(r[0]-REF[0],r[1]-REF[1]))
