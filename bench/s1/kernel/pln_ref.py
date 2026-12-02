# Python reference of PeTTaChainer tv_formulas.metta @ b0e24f9b (kernel-scope schemas).
K=800.0
def clip(s): return max(0.000001, min(0.999999, s))
def c2n(c): return (c*800)/(1-min(c,0.9999))
def n2c(n): return n/(n+K)
def var(s,c):
    cs=clip(s); return cs*(1.0-cs)/(c2n(c)+1.0)
def conf_from_var(s,V):
    if V<=0.0: return 0.9999
    cs=clip(s); mv=cs*(1.0-cs); v=min(V,mv); nB=mv/v-1.0
    return max(0.000001, nB/(nB+800.0))
def mp_conf(as_,ac,bs_a,bc_a,bs_na,bc_na):
    Va=var(bs_a,bc_a); Vna=var(bs_na,bc_na); Vz=var(as_,ac)
    sB=bs_a*as_+bs_na*(1.0-as_)
    VsB=as_*as_*Va+((1.0-as_)*(1.0-as_)*Vna+((bs_a-bs_na)**2*Vz+Vz*(Va+Vna)))
    return conf_from_var(sB,VsB)
def prod_conf(s1,V1,s2,V2,sB):
    return conf_from_var(sB, V1*V2+(V1*s2*s2+s1*s1*V2))
def And(a,b):
    (si,ci),(sa,ca)=a,b
    return (si*sa, 0.0 if (ci<=0.0 or ca<=0.0) else prod_conf(si,var(si,ci),sa,var(sa,ca),si*sa))
def MP(a,ctv):
    as_,ac=a; (bs_a,bc_a),(bs_na,bc_na)=ctv
    return (bs_a*as_+bs_na*(1.0-as_), mp_conf(as_,ac,bs_a,bc_a,bs_na,bc_na))
# --- added 01:07: ImplicationCTV, HeuristicNegativeBranch, CTVInversion (tv_formulas L157-170, L225-246, L284-320)
EMPTY=None
def neg_branch_strength(sa,sb,sb_a):
    if sa>=1.0: return sb
    return max(0.0,min(1.0,(sb-sa*sb_a)/(1.0-sa)))
def norm(t): return (0.0,0.0) if t is None else t
def ImplCTV(a,b,i):
    if isinstance(i[0],tuple): return i            # CTV passes through
    (sa,ca),(sb,cb)=norm(a),norm(b); s,c=i
    return ((s,c),(neg_branch_strength(sa,sb,s),0.25*min(ca,min(cb,c))))
def ratio_var(p,Vp,sa,Vsa,q,Vq):
    d1=sa/q; d2=p/q; d3=(p*sa)/(q*q)
    return d1*d1*Vp+(d2*d2*Vsa+d3*d3*Vq)
def inv_consistent(sa,sb,sab):
    if sa<=0.0 or sb<=0.0: return False
    return max(0.0,((sa+sb)-1.0)/sa)<=sab<=min(1.0,sb/sa)
def Inversion(a,b,ctv):
    if a is None or b is None: return EMPTY
    (sa,ca),(sb,cb)=a,b; (sb_a,cb_a),(sb_na,cb_na)=ctv
    if sb<=0.0 or sb>=1.0: return ((0.0,0.0),(0.0,0.0))
    if sa>0.0 and not inv_consistent(sa,sb,sb_a): return EMPTY
    Va=var(sb_a,cb_a); Vsa=var(sa,ca); Vsb=var(sb,cb)
    sp=min(1.0,(sb_a*sa)/sb); sn=min(1.0,((1.0-sb_a)*sa)/(1.0-sb))
    return ((sp,conf_from_var(sp,ratio_var(sb_a,Va,sa,Vsa,sb,Vsb))),(sn,conf_from_var(sn,ratio_var(1.0-sb_a,Va,sa,Vsa,1.0-sb,Vsb))))
def MPany(a,ctv):
    if isinstance(a[0],tuple): a=a[0]
    return MP(a,ctv)
# --- added 01:13: aggregate fold arithmetic (tv_formulas L185-236, L337-345)
def wbr_acc(acc,mass_tv,tv):
    # acc=(wsum,msum); mass_tv=(m,mc); tv=STV, CTV(->pos) or None
    if tv is None: return acc
    if isinstance(tv[0],tuple): tv=tv[0]
    (m,mc),(s,c)=mass_tv,tv; mass=(m*mc)*c
    return (acc[0]+s*mass, acc[1]+mass)
def wbr_universe_tv(U,acc):
    wsum,msum=acc
    if msum<=0.0 or U<=0.0: return None
    return (wsum/msum, min(1.0, msum/U))
def merge_stv(a,b):
    (m1,c1),(m2,c2)=a,b; n1=c2n(c1); n2=c2n(c2); c=n1+n2
    if c<=0.0: return ((m1+m2)/2, 0.0)
    return ((m1*n1+m2*n2)/c, c/(c+800))
def base_rate_with_prior(prior,ev):
    if prior is None: return ev
    if ev is None: return prior
    return merge_stv(prior,ev)
# --- added 01:14: aggregate folds (tv_formulas L185-220, L337-356)
def conf_to_count(c): return (c*800)/(1-min(c,0.9999))
def merge_stv(a,b):
    (m1,c1),(m2,c2)=a,b; n1=conf_to_count(c1); n2=conf_to_count(c2); n=n1+n2
    if n<=0.0: return ((m1+m2)/2,0.0)
    return ((m1*n1+m2*n2)/n, n/(n+800))
def wbr_acc(acc,mass_tv,tv):
    if tv is None: return acc
    if isinstance(tv[0],tuple): tv=tv[0]
    (m,mc),(s,c)=mass_tv,tv; mass=(m*mc)*c
    return (acc[0]+s*mass, acc[1]+mass)
def wuniv_tv(U,acc):
    w,ms=acc
    if ms<=0.0 or U<=0.0: return None
    return (w/ms, min(1.0, ms/U))
def br_with_prior(prior,ev):
    if prior is None: return ev
    if ev is None: return prior
    return merge_stv(prior,ev)
