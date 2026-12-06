"""v3.2 (sc-p1, cos answer 3 Q2): TVs of every DAG node per rendering context, used only to order
merge/revision operands the way PeTTaChainer's RevisionMergeProof does (formulas.metta: the more confident
proof is printed first; ties keep arrival order). Python port of bench/s1/kernel/pln_kernel3.c + tvf3.h.
The order only changes the printed proof term; the TV comes from the kernel. A wrong order makes the
whole-file gate fail and the file stays on the chainer, so this never changes a routed answer silently.
Context: hyp leaves (map label 'hyp') are (1,1) in the positive context and (0,1) in the negative one."""
def mn(a,b): return a if a<b else b
def mx(a,b): return a if a>b else b
def iclip(s): return mx(0.000001, mn(0.999999, s))
def c2n(c): return (c*800)/(1-mn(c,0.9999))
def ivar(s,c): cs=iclip(s); return (cs*(1.0-cs))/(c2n(c)+1.0)
def conf_from_var(s,V):
    if V<=0.0: return 0.9999
    cs=iclip(s); maxvar=cs*(1.0-cs); v=mn(V,maxvar); nB=maxvar/v-1.0; return mx(0.000001, nB/(nB+800.0))
def mp_conf(as_,ac,bsa,bca,bsn,bcn):
    Va=ivar(bsa,bca); Vna=ivar(bsn,bcn); Vz=ivar(as_,ac); sB=(bsa*as_)+(bsn*(1.0-as_))
    VarsB=((as_*as_)*Va)+((((1.0-as_)*(1.0-as_))*Vna)+((((bsa-bsn)*(bsa-bsn))*Vz)+(Vz*(Va+Vna))))
    return conf_from_var(sB,VarsB)
def MP(a,p,n): return ((p[0]*a[0])+(n[0]*(1-a[0])), mp_conf(a[0],a[1],p[0],p[1],n[0],n[1]))
def prod_conf(s1,V1,s2,V2,sB): return conf_from_var(sB,(V1*V2)+((V1*(s2*s2))+((s1*s1)*V2)))
def AND(i,a): return (i[0]*a[0], 0.0 if (i[1]<=0.0 or a[1]<=0.0) else prod_conf(i[0],ivar(i[0],i[1]),a[0],ivar(a[0],a[1]),i[0]*a[0]))
def MERGE(a,b):
    n1=c2n(a[1]); n2=c2n(b[1]); c=n1+n2
    return ((a[0]+b[0])/2,0.0) if c<=0.0 else (((a[0]*n1)+(b[0]*n2))/c, c/(c+800))
def OR(i,a):
    s=(i[0]+a[0])-(i[0]*a[0])
    return (s, 0.0 if (i[1]<=0.0 or a[1]<=0.0) else prod_conf(1.0-i[0],ivar(i[0],i[1]),1.0-a[0],ivar(a[0],a[1]),s))
def neg_branch_s(sa,sb,sba): return sb if sa>=1.0 else mx(0.0, mn(1.0, (sb-(sa*sba))/(1.0-sa)))
def IMPLCTV(a,b,i): return (i, (neg_branch_s(a[0],b[0],i[0]), 0.25*mn(a[1], mn(b[1], i[1]))))
def inv_consistent(sa,sb,sab):
    if sa<=0.0 or sb<=0.0: return False
    return mx(0.0, ((sa+sb)-1.0)/sa) <= sab <= mn(1.0, sb/sa)
def ratio_var(p,Vp,sa,Vsa,q,Vq):
    d1=sa/q; d2=p/q; d3=(p*sa)/(q*q); return ((d1*d1)*Vp)+(((d2*d2)*Vsa)+((d3*d3)*Vq))
def INV(a,b,i):
    if b[0]<=0.0 or b[0]>=1.0: return ((0.0,0.0),(0.0,0.0))
    if a[0]>0.0 and not inv_consistent(a[0],b[0],i[0][0]): return None
    Va=ivar(i[0][0],i[0][1]); Vsa=ivar(a[0],a[1]); Vsb=ivar(b[0],b[1])
    sp=mn(1.0,(i[0][0]*a[0])/b[0]); sn=mn(1.0,((1.0-i[0][0])*a[0])/(1.0-b[0]))
    return ((sp,conf_from_var(sp,ratio_var(i[0][0],Va,a[0],Vsa,b[0],Vsb))),(sn,conf_from_var(sn,ratio_var(1.0-i[0][0],Va,a[0],Vsa,1.0-b[0],Vsb))))
def ORPROJ(e,d):
    if d[0]>=1.0: return (0.0,0.0)
    den=1.0-d[0]; su=mn(1.0, mx(0.0, (e[0]-d[0])/den)); Ve=ivar(e[0],e[1]); Vd=ivar(d[0],d[1]); den2=den*den; sl=(1.0-e[0])/den2
    Vu=(Ve/den2)+((sl*sl)*Vd); return (su, 0.0 if (e[1]<=0.0 or d[1]<=0.0) else conf_from_var(su,Vu))
class Eval:
    """D: {id: (op, children, params)}; hyp: ids of 'hyp' leaves; neg: evaluate with hyp leaves at (0,1)."""
    def __init__(s,D,hyp,neg): s.D=D; s.hyp=hyp; s.neg=neg; s.m={}
    def __call__(s,i):
        if i in s.m: return s.m[i]
        op,ch,p=s.D[i]; e=s; r=None
        if op=='L': r=(0.0,1.0) if (s.neg and i in s.hyp) else (p[0],p[1])
        elif op=='A':
            r=e(ch[0])
            for x in ch[1:]: r=AND(r,e(x))
        elif op=='O':
            r=(0.0,1.0)
            for x in ch: r=OR(r,e(x))
        elif op=='B':
            r=e(ch[0])
            for x in ch[1:]: r=OR(r,e(x))
        elif op=='M': r=MP(e(ch[0]),(p[0],p[1]),(p[2],p[3]))
        elif op=='R':
            r=e(ch[0])
            for x in ch[1:]:
                b=e(x); r=MERGE(r,b) if r[1]>=b[1] else MERGE(b,r)
        elif op=='X':
            r=e(ch[0])
            for x in ch[1:]:
                b=e(x)
                if b[1]>r[1]: r=b
        elif op=='P': r=ORPROJ(e(ch[0]),e(ch[1]))
        elif op=='C': c=IMPLCTV((p[0],p[1]),(p[2],p[3]),(p[4],p[5])); r=MP(e(ch[0]),c[0],c[1])
        elif op in 'VW':
            c=((p[4],p[5]),(p[6],p[7])) if op=='V' else IMPLCTV((p[0],p[1]),(p[2],p[3]),(p[4],p[5]))
            iv=INV((p[0],p[1]),(p[2],p[3]),c); r=(0.0,0.0) if iv is None else MP(e(ch[0]),iv[0],iv[1])
        elif op=='G': a=e(ch[0]); r=(1.0-a[0],a[1])
        elif op=='J':
            # p2c: p2b P5 AndMarginalProjection (pln_kernel3 'J'): (s, n/(n+800)), n = s*c2n(c)
            a=e(ch[0]); n=a[0]*c2n(a[1]); r=(a[0], n/(n+800.0))
        elif op=='F':
            # p2a P9 BaseRateAcc fold (pln_kernel3 'F')
            w=0.0; cs=0.0
            for x in ch: t=e(x); w=w+(t[0]*t[1]); cs=cs+t[1]
            r=(w/cs, cs/(cs+800.0))
        elif op=='U':
            # p2a P9: V with node rates ch[1], ch[2]
            iv=INV(e(ch[1]),e(ch[2]),((p[0],p[1]),(p[2],p[3]))); r=(0.0,0.0) if iv is None else MP(e(ch[0]),iv[0],iv[1])
        else: r=(0.0,0.0)
        s.m[i]=r; return r
