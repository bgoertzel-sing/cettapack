#!/usr/bin/env python3
# flyingraven Sam: sensitivity of the answer to the (IntSet flies) base-rate fold.
# Sam = merge(MP@L233, Not@L156) (trace6 numbering, out6/flyingraven.stdout; exact pair found by fr_sam6.py).
# MP@L233 implication CTV neg branch = HeuristicNegativeBranch: strength 0 (flies sb < 0.98), conf 0.25*min(cBird,cFlies,0.9).
mn=min;mx=max
def iclip(s): return mx(1e-6,mn(1-1e-6,s))
def c2n(c): return (c*800)/(1-mn(c,0.9999))
def ivar(s,c): cs=iclip(s); return (cs*(1-cs))/(c2n(c)+1.0)
def cfv(s,V):
    if V<=0: return 0.9999
    cs=iclip(s); mv=cs*(1-cs); v=mn(V,mv); nB=mv/v-1.0; return mx(1e-6,nB/(nB+800.0))
def MP(a,p,n):
    as_,ac=a; bsa,bca=p; bsn,bcn=n
    Va=ivar(bsa,bca); Vna=ivar(bsn,bcn); Vz=ivar(as_,ac)
    sB=bsa*as_+bsn*(1-as_)
    V=as_*as_*Va+((1-as_)*(1-as_)*Vna+((bsa-bsn)**2*Vz+Vz*(Va+Vna)))
    return (sB,cfv(sB,V))
def mg(a,b):
    n1=c2n(a[1]);n2=c2n(b[1]);c=n1+n2; return ((a[0]*n1+b[0]*n2)/c,c/(c+800))
T=(0.9636833710184354,0.902011854694304)
NOT=(0.010003750727324512,0.13477229115011571)
ANT=(0.989998536846224,0.9000815005942796)
cB=0.3600004096001475
ok=MP(ANT,(0.99,0.9),(0.0,0.09000010240003688))==(0.9800985514777617,0.9004930669973665)
print('CANARY MP@L233', 'MATCH' if ok else 'MISMATCH')
for fl in [(0.16666666666666666,1e-6),(0.9899962492725951,0.18000067240012108),(0.5000018332250735,0.35999862737166705),(0.4361826302517573,0.4139075084226797),(0.46587,0.38695),(0.41012593044046514,0.4408619357836116),(0.40,0.9)]:
    nc=0.25*mn(cB,mn(fl[1],0.9)); r=mg(MP(ANT,(0.99,0.9),(0.0,nc)),NOT)
    print('flies',fl,'negc %.17g'%nc,'Sam',r,'EXACT' if r==T else 'diff %.2e'%abs(r[0]-T[0]))
