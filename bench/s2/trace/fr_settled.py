# Replay of PeTTaChainer tv_formulas CTVInversionFormula (b0e24f9b image-base L284-326, ideal-var L30, ideal-conf-from-var L37).
# Frechet InversionConsistency (tv_formulas L166-180) included: inconsistent -> None (= chainer (empty)); canary lines below must match the traced chainer output first.
K=800.0
def clip(s): return max(1e-6,min(1-1e-6,s))
def c2n(c): return c*K/(1-min(c,0.9999))
def ivar(s,c): cs=clip(s); return cs*(1-cs)/(c2n(c)+1.0)
def cfv(s,V):
    if V<=0: return 0.9999
    cs=clip(s); mv=cs*(1-cs); v=min(V,mv); nB=mv/v-1.0; return max(1e-6,nB/(nB+K))
def rvar(p,Vp,sa,Vsa,q,Vq):
    d1=sa/q; d2=p/q; d3=p*sa/(q*q); return d1*d1*Vp+d2*d2*Vsa+d3*d3*Vq
def inv(a,b,i):
    (sa,ca),(sb,cb),(sba,cba)=a,b,i
    if sb<=0 or sb>=1: return ((0,0),(0,0))
    if sa>0 and not (max(0.0,(sa+sb-1.0)/sa)<=sba<=min(1.0,sb/sa)): return None  # InversionConsistency -> (empty)
    Va,Vsa,Vsb=ivar(sba,cba),ivar(sa,ca),ivar(sb,cb)
    sp=min(1.0,sba*sa/sb); sn=min(1.0,(1-sba)*sa/(1-sb))
    return ((sp,cfv(sp,rvar(sba,Va,sa,Vsa,sb,Vsb))),(sn,cfv(sn,rvar(1-sba,Va,sa,Vsa,1-sb,Vsb))))
if __name__=='__main__':
    ok=True
    for lab,a,b,want in [('L29',(0.9899962492725951,0.18000067240012108),(0.9899985362974348,0.3600004096001475),(0.989997712971779,0.13392215823345574)),
                         ('L97',(0.9899985362974348,0.3600004096001475),(0.5000018332250735,0.35999862737166705),None)]:
        r=inv(a,b,(0.99,0.9)); got=None if r is None else r[0]
        m=(got is None and want is None) or (got is not None and want is not None and abs(got[0]-want[0])<1e-12 and abs(got[1]-want[1])<1e-12); ok&=m
        print('CANARY',lab,'got',got,'want',want,'MATCH' if m else 'MISMATCH')
    print('CANARY_ALL', 'PASS' if ok else 'FAIL')

# ImplicationCTVFormula negative branch (tv_formulas L225-236): HeuristicNegativeBranchFormula(normalize(atv), normalize(btv), itv)
def negbr(a,b,i):
    (sa,ca),(sb,cb),(sba,cba)=a,b,i
    s=sb if sa>=1.0 else max(0.0,min(1.0,(sb-sa*sba)/(1.0-sa)))
    return (s,0.25*min(ca,min(cb,cba)))
def neg_canaries():
    bird=(0.9899985362974348,0.3600004096001475); it=(0.99,0.9); ok=True
    for lab,fl,want in [('L93',(0.5000018332250735,0.35999862737166705),(0.0,0.08999965684291676)),
                        ('L117',(0.4361826302517573,0.4139075084226797),(0.0,0.09000010240003688))]:
        got=negbr(bird,fl,it); m=got[0]==want[0] and abs(got[1]-want[1])<1e-15; ok&=m
        print('NEG_CANARY',lab,'got',got,'want',want,'MATCH' if m else 'MISMATCH')
    settled=(0.41012593044046514,0.4408619357836116)
    print('SETTLED flies fold (L225, last value) ->',negbr(bird,settled,it),'(same as L117 => Sam bird-path MP identical)')
    print('NEG_CANARY_ALL','PASS' if ok else 'FAIL')
if __name__=='__main__': neg_canaries()
