#!/usr/bin/env python3
# w2 Q4 replay: out6/w2.stdout L156 ImplCTV -> L158 MP -> L160 ImplCTV -> L162 MP (c_promoted enters at L156 as b and L160 as a).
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
R=(1.0,0.9); TIM=(0.015625,1.0e-06); TOW=(0.9999676260323698,0.029509138575679505); IN=(0.5643,0.8999999998953455)
REF159=(0.5643,0.8994997074047136); REF=(0.9999856707680543,0.0016164172995856547)
for nm,pro in (('chainer prior (1/64,1e-6)',(0.015625,1.0e-06)),('refined static fold',TOW)):
    p,n=implctv(TIM,pro,R); x=mp(IN,p,n)
    p2,n2=implctv(pro,TOW,R); q=mp(x,p2,n2)
    print(nm,'L159',repr(x),'EXACT' if x==REF159 else 'diff','Q4',repr(q),'EXACT' if q==REF else 'diff s=%.3g c=%.3g'%(q[0]-REF[0],q[1]-REF[1]))
