# export_kb3.py (v2): ground a PeTTaChainer example KB into an op DAG for pln_kernel3.c, per KB.
# Ops: L id s c | A id k c.. (And fold) | B id k c.. (Or connective) | O id k c.. (Or fold from (0,1))
#      M id ch P N (CTV MP) | C id ch a b i (STV impl MP via ImplicationCTV) | V id ch a b P N (MP via Inversion of CTV)
#      W id ch a b i (Inversion of ImplicationCTV) | P id or other (OrProjection) | R/X id k c.. (revision / overlap max-conf)
#      F id k c.. (p2a P9: BaseRateAcc fold, wsum+=s*c, csum+=c -> (wsum/csum, csum/(csum+800)))
#      U id ch fa fb P N (p2a P9: V with node-valued base rates fa, fb)
#      J id 1 c (p2b P5: AndMarginalProjection (s, n/(n+800)), n = s*c2n(c))
# Q qi k ids..   argv[1]=example.metta argv[2]=map out
import sys,re,os
def tok(s): s=re.sub(r';[^\n]*','',s); return re.findall(r'\(|\)|[^\s()]+',s)
def parse(ts):
    out=[];st=[out]
    for t in ts:
        if t=='(': n=[]; st[-1].append(n); st.append(n)
        elif t==')': st.pop()
        else: st[-1].append(t)
    return out
def T(x): return tuple(T(y) for y in x) if isinstance(x,list) else x
def S(x): return '('+' '.join(S(y) for y in x)+')' if isinstance(x,tuple) else x
def isv(x): return type(x) is str and x[:1]=='$'
def hasv(x): return isv(x) or (isinstance(x,tuple) and any(hasv(y) for y in x))
def match(p,g,b):
    if isv(p):
        if p in b: return b if b[p]==g else None
        b=dict(b); b[p]=g; return b
    if isinstance(p,tuple):
        if not isinstance(g,tuple) or len(p)!=len(g): return None
        for x,y in zip(p,g):
            b=match(x,y,b)
            if b is None: return None
        return b
    return b if p==g else None
def sub(x,b): return b.get(x,x) if isv(x) else (tuple(sub(y,b) for y in x) if isinstance(x,tuple) else x)
def stv(t): return (float(t[1]),float(t[2]))
top=[T(x) for x in parse(tok(open(sys.argv[1]).read())) if isinstance(x,list)]
# Opt-in interval contract (per pack): the form (cettapack-contract interval-andor) switches And/Or folds and rule MP to
# the interval ops I/J/N of tvi3.h. Absent (default): op letters A/B/M, output byte-identical to the bit-exact path.
IV=any(f==('cettapack-contract','interval-andor') for f in top); OPA,OPB,OPM=('I','J','N') if IV else ('A','B','M')
KB={}; tests=[]; unsup=set(); BUD=[]  # BUD[i]: budget literal of tests[i] (str), for P9 (c)
DEFS={}  # p2b P7: top-level (= (f ..) body) definitions (fold-function whitelist: KeepAcc)
def K(kb): return KB.setdefault(kb,{'facts':{},'rules':[],'br':[],'gen':0,'scbr':[]})
def snap(kb,new=True):
    # new=False (collapse/test forms): an unknown KB stays unknown (-> UNSUPPORTED query-kb), as before step 0
    if not new and kb not in KB: return kb
    # p2a step 0: every query form (bare, collapse, test) sees the KB state at its own position (copy of facts,
    # rules, base rates, prior confidence), not the state after the whole file
    kb0=K(kb); key='%s@q%d'%(kb,len(tests)); KB[key]={'facts':dict(kb0['facts']),'rules':list(kb0['rules']),'br':list(kb0['br']),'pc':kb0.get('pc',1e-06),
             'scbr':list(kb0['scbr']),'gen':(kb,kb0['gen']),'drop':kb0.get('drop',0)}; return key
for f in top:
    if f[0]=='compileadd' and len(f)==3 and isinstance(f[2],tuple) and f[2][0]==':':
        k=K(f[1]); k['gen']+=1; _,nm,body,tv=f[2]; nm=S(nm) if isinstance(nm,tuple) else nm
        nm=S(nm) if isinstance(nm,tuple) else nm
        if isinstance(body,tuple) and body[0]=='Implication':
            ant=body[1]; ctv=(stv(tv[1]),stv(tv[2])) if tv[0]=='CTV' else None; sv=stv(tv) if tv[0]=='STV' else None
            kind={'And':'and','Or':'or','Exists':'ex','KnownExistential':'kex','ExistentialResidual':'eres'}.get(ant[0],'one')
            if kind in ('kex','eres'): parts=list(ant[2][1:]) if ant[2][0]=='And' else [ant[2]]
            else: parts=list(ant[1:]) if kind in('and','or') else ([ant[2]] if kind=='ex' else [ant])
            head=body[2]
            if isinstance(head,tuple) and head[0]=='Exists':
                head=('ExistentialClaim',sub(head[2],{v:('exists-slot',str(i)) for i,v in enumerate(head[1])}))
            k['rules'].append(dict(nm=nm,kind=kind,ant=ant,parts=parts,head=head,ctv=ctv,stv=sv,xvars=ant[1] if kind in ('kex','eres') else None,xbody=ant[2] if kind in ('kex','eres') else None))
        elif tv[0]=='STV' and not hasv(body): k['facts'][body]=(nm,)+stv(tv)
        else: unsup.add('compileadd-shape '+S(body)[:60]); k['drop']=k.get('drop',0)+1
    elif f[0]=='set-base-rate': K(f[1])['br'].append((f[2],stv(f[3]))); K(f[1])['gen']+=1
    elif f[0]=='store-computed-base-rate!' and len(f)>=3: K(f[1])['scbr'].append(f[2]); K(f[1])['gen']+=1
    elif f[0]=='clear-base-rate' and len(f)==3: k=K(f[1]); k['br']=[x for x in k['br'] if x[0]!=f[2]]; k['gen']+=1
    elif f[0]=='set-concept-prior-confidence': K(f[1])['pc']=float(f[2])
    elif f[0]=='query' and len(f)==4 and isinstance(f[3],tuple) and f[3][0]==':':
        tests.append((snap(f[2]),f[3][2],['from-r1-stdout'])); BUD.append(f[1])
    elif f[0]=='collapse' and len(f)==2 and isinstance(f[1],tuple) and f[1][0]=='query' and len(f[1])==4 and isinstance(f[1][3],tuple) and f[1][3][0]==':':
        tests.append((snap(f[1][2],False),f[1][3][2],[])); BUD.append(f[1][1])
    elif f[0]=='test' and isinstance(f[1],tuple) and (f[1][0]=='query' or (f[1][0]=='collapse' and isinstance(f[1][1],tuple) and f[1][1][0]=='query')):
        q=f[1] if f[1][0]=='query' else f[1][1]; tests.append((snap(q[2],False),q[3][2],re.findall(r'STV ([0-9.e-]+) ([0-9.e-]+)',S(f[2])))); BUD.append(q[1])
    elif f[0]=='=' and len(f)==3 and isinstance(f[1],tuple) and f[1] and type(f[1][0]) is str: DEFS.setdefault(f[1][0],[]).append((f[1],f[2]))
def c2n(c): return (c*800)/(1-min(c,0.9999))
def pymerge(a,b):
    n1=c2n(a[1]); n2=c2n(b[1]); c=n1+n2
    return (((a[0]*n1)+(b[0]*n2))/c, c/(c+800))
_FB={}
def fold_br(bk,t):
    # memo: KB facts are fixed once parsing is done (sc-p1 Do 2a)
    kx=(bk,t)
    if kx not in _FB: _FB[kx]=_fold_br(bk,t)
    return _FB[kx]
def _fold_br(bk,t):
    if not (isinstance(t,tuple) and len(t)==3 and t[0]=='Inheritance'): return None
    F=KB[bk]['facts']; inh=[(a,v) for a,v in F.items() if isinstance(a,tuple) and a[0]=='Inheritance' and len(a)==3]
    subj=set(a[1] for a,v in inh); con=set()
    for a,v in inh: con.add(a[1]); con.add(a[2])
    for a in F:
        if isinstance(a,tuple) and a[0]=='Member' and len(a)==3: con.add(a[2])
    if t[2] not in con: return None
    prior=(1.0/len(con), KB[bk].get('pc',1e-06)); ch=[v for a,v in inh if a[2]==t[2]]
    if not ch: return prior
    m=1.0/len(subj); w=0.0; ms=0.0
    for nm,sv,cv in ch:
        mass=(m*1.0)*cv; w=w+(sv*mass); ms=ms+mass
    return pymerge(prior,(w/ms,min(1.0,ms)))
def br(kb,t):
    for p,tv in KB[kb]['br']:
        if match(p,t,{}) is not None: return tv
    return fold_br(KB[kb].get('base',kb),t)
def br_prov(kb,t):
    # v3.2 (cos answer 3 Q2): the base-rate proof PeTTaChainer prints in (inverted R with PA PB): cpu for a
    # set-base-rate or prior-only base rate, (foldall-proof n1 n2 ..) for one folded over member facts (KB order).
    for p,tv in KB[kb]['br']:
        if match(p,t,{}) is not None: return 'cpu'
    bk=KB[kb].get('base',kb)
    if not (isinstance(t,tuple) and len(t)==3 and t[0]=='Inheritance'): return 'cpu'
    F=KB[bk]['facts']; ns=[v[0] for a,v in F.items() if isinstance(a,tuple) and a[0]=='Inheritance' and len(a)==3 and a[2]==t[2]]
    return '(foldall-proof %s)'%' '.join(ns) if ns else 'cpu'
_IX=[None,None]
def cands(p,pool):
    # index by (arity, head) and (arity, head, position, constant); lists keep pool order (sc-p1 Do 2a)
    if _IX[0] is not pool:
        d={}; d2={}
        for a in pool:
            if isinstance(a,tuple) and a and not isv(a[0]):
                d.setdefault((len(a),a[0]),[]).append(a)
                for i in range(1,len(a)):
                    if type(a[i]) is str: d2.setdefault((len(a),a[0],i,a[i]),[]).append(a)
        _IX[0]=pool; _IX[1]=d; _IX.append(None) if len(_IX)<3 else None; _IX[2]=d2
    if isinstance(p,tuple) and p and not isv(p[0]):
        best=_IX[1].get((len(p),p[0]),[])
        for i in range(1,len(p)):
            if type(p[i]) is str and p[i][:1]!='$':
                l=_IX[2].get((len(p),p[0],i,p[i]),[])
                if len(l)<len(best): best=l
                if not best: break
        return best
    return pool
# ---- p2b (t-2026-12-06-cettapack-sc-p2b-p5-p7): P5 And-statements, P7a/b scalar Compute + numeric FoldAll ----
# Design: p2-coverage-design.md section 3. K3_P5=0 / K3_P7=0 turn each part off (then the export is byte-identical
# to p2a ff7f692). A query the design's conditions cannot serve exactly is REFUSED (falls back to the chainer).
P5=os.environ.get('K3_P5','1')=='1'; P7_ON=[os.environ.get('K3_P7','1')=='1']
P5_MAXC=int(os.environ.get('K3_P5_MAXC','4096')); P5_MAXM=int(os.environ.get('K3_P5_MAXM','7'))
# budget floor (like p2a P9 (c), empirical): a query served through a marginal (J), a Compute or a FoldAll routes only
# if its literal budget >= K3_P57_BMIN + K3_P57_BPER * w, w = goal statements of its derivation + the fold elements'
# derivations (bench/sc-cov budget sweep, evidence/p2b-2026-12-06/budget_sweep.txt)
P57_BMIN=int(os.environ.get('K3_P57_BMIN','6')); P57_BPER=int(os.environ.get('K3_P57_BPER','2'))
class Refuse(Exception): pass
# p2c (t-2026-12-06-cettapack-sc-p2c-live): proof-form annotations for the live router (pool labels, FoldAll element
# proofs). K3_P2C=0 turns them off (then the export is byte-identical to main 1217669).
P2C=os.environ.get('K3_P2C','1')=='1'; FOLDG={}; CPUF=[]
NUMI=re.compile(r'-?[0-9]+$'); NUMF=re.compile(r'-?[0-9]+\.[0-9]+(?:e[-+]?[0-9]+)?$')
def num(t):
    # MeTTa number token -> int / float; None for a non-number. A float token must be in the printer's canonical form.
    if type(t) is not str: return None
    if NUMI.match(t): return int(t)
    if NUMF.match(t):
        v=float(t)
        if repr(v)!=t: raise Refuse('p7-a non-canonical number '+t)
        return v
    return None
def fmtnum(v):
    if type(v) is int: return str(v)
    if v!=v or v in (float('inf'),float('-inf')) or not (v==0.0 or 1e-4<=abs(v)<1e15): raise Refuse('p7-a float %r outside the printable range'%v)
    return repr(v)
def is_compute(x): return isinstance(x,tuple) and len(x) in (4,5) and x[0]=='Compute' and isinstance(x[2],tuple) and (len(x)==4 or x[3]=='->')
def is_fold(x): return isinstance(x,tuple) and len(x)==7 and x[0]=='FoldAll' and x[5]=='->'
P7_WL=('+','-','*','NotEqual')
def compute_val(x,b):
    # (a) whitelisted builtins only: + - * on int/float (IEEE double, int op int stays int), NotEqual
    f=x[1]; args=sub(x[2],b)
    if f not in P7_WL: raise Refuse('p7-a builtin %s not whitelisted'%S(f))
    if hasv(args) or len(args)!=2: raise Refuse('p7-a compute arguments '+S(args))
    if f=='NotEqual':
        na=num(args[0]) if type(args[0]) is str else None; nb=num(args[1]) if type(args[1]) is str else None
        if na is not None and nb is not None and type(na)!=type(nb): raise Refuse('p7-a NotEqual int/float '+S(args))
        return 'True' if args[0]!=args[1] else 'False'
    a=num(args[0]); c=num(args[1])
    if a is None or c is None: raise Refuse('p7-a non-numeric arguments '+S(args))
    return fmtnum(a+c if f=='+' else (a-c if f=='-' else a*c))
def compute_bind(x,b):
    o=x[-1]
    if x[1]=='NotEqual' and hasv(sub(o,b)): raise Refuse('p7-a NotEqual with an unbound result')
    return match(o,compute_val(x,b),b)
# -- TV formulas in Python, bit-exact with tvf3.h / pln_kernel3.c (same operations, same order; IEEE double) --
def t_mn(a,b): return a if a<b else b
def t_mx(a,b): return a if a>b else b
def t_iclip(s): return t_mx(0.000001,t_mn(0.999999,s))
def t_c2n(c): return (c*800)/(1-t_mn(c,0.9999))
def t_ivar(s,c): cs=t_iclip(s); return (cs*(1.0-cs))/(t_c2n(c)+1.0)
def t_cfv(s,V):
    if V<=0.0: return 0.9999
    cs=t_iclip(s); maxvar=cs*(1.0-cs); v=t_mn(V,maxvar); nB=maxvar/v-1.0; return t_mx(0.000001,nB/(nB+800.0))
def t_mpc(as_,ac,bsa,bca,bsn,bcn):
    Va=t_ivar(bsa,bca); Vna=t_ivar(bsn,bcn); Vz=t_ivar(as_,ac); sB=(bsa*as_)+(bsn*(1.0-as_))
    VarsB=((as_*as_)*Va)+((((1.0-as_)*(1.0-as_))*Vna)+((((bsa-bsn)*(bsa-bsn))*Vz)+(Vz*(Va+Vna))))
    return t_cfv(sB,VarsB)
def t_MP(a,P,N): return ((P[0]*a[0])+(N[0]*(1-a[0])), t_mpc(a[0],a[1],P[0],P[1],N[0],N[1]))
def t_pc(s1,V1,s2,V2,sB): return t_cfv(sB,(V1*V2)+((V1*(s2*s2))+((s1*s1)*V2)))
def t_and(i,a): return (i[0]*a[0], 0.0 if (i[1]<=0.0 or a[1]<=0.0) else t_pc(i[0],t_ivar(i[0],i[1]),a[0],t_ivar(a[0],a[1]),i[0]*a[0]))
def t_merge(a,b):
    n1=t_c2n(a[1]); n2=t_c2n(b[1]); c=n1+n2
    if c<=0.0: return ((a[0]+b[0])/2,0.0)
    return (((a[0]*n1)+(b[0]*n2))/c, c/(c+800))
def t_or(i,a):
    s=(i[0]+a[0])-(i[0]*a[0]); return (s, 0.0 if (i[1]<=0.0 or a[1]<=0.0) else t_pc(1.0-i[0],t_ivar(i[0],i[1]),1.0-a[0],t_ivar(a[0],a[1]),s))
def t_hneg(a,b,i): return (b[0] if a[0]>=1.0 else t_mx(0.0,t_mn(1.0,(b[0]-(a[0]*i[0]))/(1.0-a[0]))), 0.25*t_mn(a[1],t_mn(b[1],i[1])))
def t_invc(sa,sb,sab):
    if sa<=0.0 or sb<=0.0: return False
    return (t_mx(0.0,((sa+sb)-1.0)/sa)<=sab) and (sab<=t_mn(1.0,sb/sa))
def t_rv(p,Vp,sa,Vsa,q,Vq): d1=sa/q; d2=p/q; d3=(p*sa)/(q*q); return ((d1*d1)*Vp)+(((d2*d2)*Vsa)+((d3*d3)*Vq))
def t_INV(a,b,ip):
    if b[0]<=0.0 or b[0]>=1.0: return ((0.0,0.0),(0.0,0.0))
    if a[0]>0.0 and not t_invc(a[0],b[0],ip[0]): return None
    Va=t_ivar(ip[0],ip[1]); Vsa=t_ivar(a[0],a[1]); Vsb=t_ivar(b[0],b[1])
    sp=t_mn(1.0,(ip[0]*a[0])/b[0]); sn=t_mn(1.0,((1.0-ip[0])*a[0])/(1.0-b[0]))
    return ((sp,t_cfv(sp,t_rv(ip[0],Va,a[0],Vsa,b[0],Vsb))),(sn,t_cfv(sn,t_rv(1.0-ip[0],Va,a[0],Vsa,1.0-b[0],Vsb))))
def t_orproj(e,d):
    if d[0]>=1.0: return (0.0,0.0)
    den=1.0-d[0]; su=t_mn(1.0,t_mx(0.0,(e[0]-d[0])/den)); Ve=t_ivar(e[0],e[1]); Vd=t_ivar(d[0],d[1]); den2=den*den; sl=(1.0-e[0])/den2
    Vu=(Ve/den2)+((sl*sl)*Vd); return (su, 0.0 if (e[1]<=0.0 or d[1]<=0.0) else t_cfv(su,Vu))
def t_marg(a): n=a[0]*t_c2n(a[1]); return (a[0], n/(n+800.0))   # AndMarginalProjection (tv_formulas.metta L120)
def t_andproj(ab,a): return (0.0,0.0) if a[0]==0.0 else (t_mn(1.0,ab[0]/a[0]), t_mn(ab[1],a[1]))   # AndProjection
TVC={}
def tve(i):
    # TV of DAG node i, as pln_kernel3 computes it; an empty node raises Refuse
    if i in TVC: return TVC[i]
    p=out[i].split(); op=p[0]; fl=lambda k: float(p[k])
    def chl(): k=int(p[2]); return [int(x) for x in p[3:3+k]]
    if op=='L': r=(fl(2),fl(3))
    elif op=='A':
        c=chl(); r=tve(c[0])
        for x in c[1:]: r=t_and(r,tve(x))
    elif op=='O':
        r=(0.0,1.0)
        for x in chl(): r=t_or(r,tve(x))
    elif op=='B':
        c=chl(); r=tve(c[0])
        for x in c[1:]: r=t_or(r,tve(x))
    elif op=='R':
        c=chl(); r=tve(c[0])
        for x in c[1:]: b=tve(x); r=t_merge(r,b) if r[1]>=b[1] else t_merge(b,r)
    elif op=='X':
        c=chl(); r=tve(c[0])
        for x in c[1:]:
            b=tve(x)
            if b[1]>r[1]: r=b
    elif op=='M': r=t_MP(tve(int(p[2])),(fl(3),fl(4)),(fl(5),fl(6)))
    elif op=='C': a,b,ii=(fl(3),fl(4)),(fl(5),fl(6)),(fl(7),fl(8)); r=t_MP(tve(int(p[2])),ii,t_hneg(a,b,ii))
    elif op in 'VW':
        a,b,ii=(fl(3),fl(4)),(fl(5),fl(6)),(fl(7),fl(8)); iv=t_INV(a,b,ii)
        if iv is None: raise Refuse('p5 empty inversion inside a P5 candidate')
        r=t_MP(tve(int(p[2])),iv[0],iv[1])
    elif op=='U':
        iv=t_INV(tve(int(p[3])),tve(int(p[4])),(fl(5),fl(6)))
        if iv is None: raise Refuse('p5 empty inversion inside a P5 candidate')
        r=t_MP(tve(int(p[2])),iv[0],iv[1])
    elif op=='P': r=t_orproj(tve(int(p[2])),tve(int(p[3])))
    elif op=='F':
        w=0.0; cs=0.0
        for x in chl(): a=tve(x); w=w+(a[0]*a[1]); cs=cs+a[1]
        r=(w/cs, cs/(cs+800.0))
    elif op=='G': a=tve(chl()[0]); r=(1.0-a[0],a[1])
    elif op=='J': r=t_marg(tve(chl()[0]))
    else: raise Refuse('p5 unknown op '+op)
    TVC[i]=r; return r
# -- P5 state --
MARGS_C={}; DAND_C={}; SRCS={}; JSRC={}; USED57=[False]; FOLDW={}; N57=set()
def kids(i):
    p=out[i].split(); op=p[0]
    if op=='L': return []
    if op in 'MCVW': return [int(p[2])]
    if op=='U': return [int(p[2]),int(p[3]),int(p[4])]
    if op=='P': return [int(p[2]),int(p[3])]
    return [int(x) for x in p[3:3+int(p[2])]]
U57={}
def uses57(i):
    # does node i depend on a P5/P7 source (a marginal J or a cpu leaf)?
    if i not in U57: U57[i]=i in N57 or any(uses57(c) for c in kids(i))
    return U57[i]
def needs_floor(x):
    # an answer whose TV is the same without its P5/P7 sources (an X whose max-confidence child is P5/P7-free) does
    # not depend on how far the chainer's search got into them: no floor (it is answered as p2a answers it)
    if not uses57(x): return False
    if out[x][0]=='X':
        fr=[c for c in kids(x) if not uses57(c)]
        if fr:
            r=tve(fr[0])
            for c in fr[1:]:
                b=tve(c)
                if b[1]>r[1]: r=b
            return r!=tve(x)
    return True
def margs(kb):
    # conjunct -> [(stored And fact, index)], over the KB's STV And facts (each yields (marginal-proj i src), ev {src})
    if kb not in MARGS_C:
        d={}
        F=KB[kb]['facts']
        for a in F:
            if isinstance(a,tuple) and len(a)>2 and a[0]=='And' and not F[a][0].startswith('hyp'):
                for j,x in enumerate(a[1:]): d.setdefault(x,[]).append((a,j))
        MARGS_C[kb]=d
    return MARGS_C[kb]
def dand(kb):
    # conjunct -> rule-derived (non-fact) And atoms containing it: condition (c), such a source falls back. A hypothetical
    # And (the antecedent of an Implication query, a 'hyp' fact) is not modelled either: the chainer's (ctx proof ..)
    # premises are not marginal projections
    if kb not in DAND_C:
        d={}; F=KB[kb]['facts']
        for x in AT[kb]:
            if isinstance(x,tuple) and len(x)>2 and x[0]=='And' and (x not in F or F[x][0].startswith('hyp')):
                for y in x[1:]: d.setdefault(y,[]).append(x)
        DAND_C[kb]=d
    return DAND_C[kb]
def p5_marginal(kb,a,S_,j):
    # (marginal-proj j S_) as a source of atom a: op J over S_'s leaf. Refusals (a) and (c).
    F=KB[kb]['facts']; nm,s,c=F[S_]
    if der[kb].get(S_): REFUSE.append('p5-c rule-derived proofs of the And source '+S(S_)); return None
    others=[x for i,x in enumerate(S_[1:]) if i!=j]
    def indep(o): return o in F or bool(der[kb].get(o)) or any(S2!=S_ for S2,_ in margs(kb).get(o,()))
    if others and all(indep(o) for o in others):
        # (a) the strong projection ((proj j S_) ev) can be built: it is not modelled, so it must give the marginal's TV
        if not all(o in F and not der[kb].get(o) and all(S2==S_ for S2,_ in margs(kb).get(o,())) for o in others):
            REFUSE.append('p5-a strong projection over derived evidence for '+S(a)); return None
        e=F[others[0]][1:]
        for o in others[1:]: e=t_and(e,F[o][1:])
        st=t_andproj((s,c),e); mg=t_marg((s,c))
        if st!=mg: REFUSE.append('p5-a strong projection %r != marginal %r for %s'%(st,mg,S(a))); return None
    leaf=new('L @ %r %r'%(s,c),{nm},nm); USED57[0]=True
    i=new('J @ 1 %d'%leaf,{nm},'marginal-proj %d %s'%(j,nm)); JSRC[i]=(S_,j,leaf); N57.add(i); N57.add(leaf); return i
def fact_ev(e): return frozenset(x for x in e if not (type(x) is str and x.startswith('rule:')))
def rfold(tvs):
    r=tvs[0]
    for b in tvs[1:]: r=t_merge(r,b) if r[1]>=b[1] else t_merge(b,r)
    return r
def gmerge(items):
    # the chainer's goal-level merge (merge-proof-candidates, chainer_utils.metta): fold over the live proofs in order
    acc=items[0]
    for b in items[1:]:
        if acc[1]&b[1]:
            if acc[1] and b[1] and acc[1]<=b[1]: acc=b
            elif acc[1] and b[1] and b[1]<=acc[1]: pass
            elif acc[0][1]>=b[0][1]: pass
            else: acc=b
        else:
            t=t_merge(acc[0],b[0]) if acc[0][1]>=b[0][1] else t_merge(b[0],acc[0]); acc=(t,acc[1]|b[1],('rev',acc[2],b[2]))
    return acc
def emit_merge(x):
    if type(x) is int: return x
    a,b=emit_merge(x[1]),emit_merge(x[2]); return new('R @ 2 %d %d'%(a,b),ev[a]|ev[b],'merge/revision')
def p5_goal(kb,g,comp):
    # one ground And goal: frontier over the conjuncts in query order (chainer advance-frontier-waiter-heap), then the
    # goal-level merge of all frontier results and a direct And fact, which must not depend on proof order
    from itertools import product, permutations
    F=KB[kb]['facts']; alts=[]
    if der[kb].get(g): raise Refuse('p5-c rule-derived proofs of the And goal '+S(g))
    for x in g[1:]:
        if is_compute(x): alts.append([('cpu',node(kb,x))]); continue   # P7 (b): a cpu premise is an AND part (1, 1)
        n=node(kb,x)
        if n is None: return None
        srcs=SRCS.get((kb,x),[n]); L=[('pool' if s_ in JSRC else 'ind',s_) for s_ in srcs]
        if len(srcs)>1:
            if out[n][0]!='R': raise Refuse('p5-b overlapping proofs of the conjunct '+S(x))
            tvs=[tve(s_) for s_ in srcs]
            if len(tvs)>6 or len(set(rfold(list(pm)) for pm in permutations(tvs)))>1: raise Refuse('p5-order merge of the conjunct '+S(x))
            L.append(('ind',n))
        alts.append(L)
    tot=1
    for L in alts: tot*=len(L)
    if tot>P5_MAXC: raise Refuse('p5 frontier size %d'%tot)
    cands=[]
    for combo in product(*alts):
        seen=set(); parts=[]; pools={}
        for kind,x in combo:
            fe=fact_ev(ev[x])
            if kind=='pool':
                S_,j,leaf=JSRC[x]
                if S_ in pools and (seen&fe)<=pools[S_]['fe']:
                    pp=pools[S_]; pp['idx'].add(j); pp['ord'].append(j); pp['fe']|=fe; seen|=fe; continue
                if seen&fe: raise Refuse('p5-b evidence overlap outside a same-source pool in '+S(g))
                pp={'S':S_,'idx':{j},'ord':[j],'fe':set(fe),'first':x,'leaf':leaf}; pools[S_]=pp; parts.append(('pool',pp)); seen|=fe
            else:
                if seen&fe: raise Refuse('p5-b evidence overlap outside a same-source pool in '+S(g))
                parts.append(('ind',x)); seen|=fe
        # a complete pool has the source TV, a partial pool the first marginal's TV; parts AND-folded left to right
        pn=[(p[1] if p[0]=='ind' else (p[1]['leaf'] if len(p[1]['idx'])==len(p[1]['S'])-1 else p[1]['first'])) for p in parts]
        if P2C:
            # p2c (proof form): a pool of >= 2 conjuncts from one And fact prints one (marginal-proj j SRC) per conjunct, in
            # query order. The TV node is the source leaf (complete pool) or the first marginal (partial pool); an
            # identity node X (one child) carries the label 'pool K j1 .. jK SRC' for the proof renderer. TV unchanged.
            for k_,p in enumerate(parts):
                if p[0]=='pool' and len(p[1]['ord'])>=2:
                    pn[k_]=new('X @ 1 %d'%pn[k_],ev[pn[k_]],'pool %d %s %s'%(len(p[1]['ord']),' '.join(map(str,p[1]['ord'])),F[p[1]['S']][0]))
        e=U([x for _,x in combo])
        c=pn[0] if len(pn)==1 else new('A @ %d %s'%(len(pn),' '.join(map(str,pn))),e,'conjunction')
        if comp: c=new('M @ %d 1.0 1.0 0.0 1.0'%c,e,'by query-compound')   # P7 (b): query-compound MP, CTV((1,1),(0,1))
        cands.append(c)
    if g in F: nm,s,c=F[g]; cands.append(new('L @ %r %r'%(s,c),{nm},nm))
    if not cands: return None
    if len(cands)==1: x=cands[0]
    else:
        if len(cands)>P5_MAXM: raise Refuse('p5-order %d goal candidates'%len(cands))
        items=[(tve(c),frozenset(ev[c]),c) for c in cands]; res=set(); best=None
        for pm in permutations(items):
            r=gmerge(pm); res.add(r[0])
            if best is None: best=r
            if len(res)>1: raise Refuse('p5-order goal merge depends on proof order in '+S(g))
        x=emit_merge(best[2])
    mp[x]+=' = '+S(g); return x
def p5_atoms(kb):
    # atoms a P5 query can bind: the closure, conjuncts of stored And facts (marginals), and conjuncts of rule-derived
    # And atoms (so that node() refuses them under (c) instead of answering nothing)
    A=AT[kb]; return list(A)+[x for x in margs(kb) if x not in A]+[x for x in dand(kb) if x not in A and x not in margs(kb)]
def solve_and(kb,pat):
    parts=list(pat[1:]); comp=any(is_compute(x) for x in parts)
    if comp: USED57[0]=True
    if comp and not P7_ON[0]: raise Refuse('p7 off: Compute in an And query')
    pool=p5_atoms(kb); gs=[]
    for b in joins(parts,{},pool):
        g=sub(pat,b)
        if hasv(g): raise Refuse('p5 unbound And goal '+S(g))
        if g not in gs: gs.append(g)
    ans=[]
    for g in gs:
        x=p5_goal(kb,g,comp)
        if x is not None: ans.append(x)
    return ans
# -- P7 (c): FoldAll, stratified after the closure of the non-fold rules --
KBREF={}
def fold_rule(r): return any(is_fold(p) for p in r['parts'])
def comp_rule(r): return any(is_compute(p) or is_fold(p) for p in r['parts'])
def exact_grain(xs):
    from fractions import Fraction
    fr=[Fraction(x) for x in xs]; g=max(f.denominator for f in fr); return sum(abs(f) for f in fr)*g<2**53
def fold_fn(fn):
    if isinstance(fn,tuple) and len(fn)==3 and fn[0]=='|->' and isinstance(fn[1],tuple) and len(fn[1])==2 and all(isv(v) for v in fn[1]) \
       and fn[1][0]!=fn[1][1] and fn[2] in (('+',fn[1][0],fn[1][1]),('+',fn[1][1],fn[1][0])): return '+'
    if type(fn) is str and len(DEFS.get(fn,[]))==1:
        h,body=DEFS[fn][0]
        if len(h)==3 and isv(h[1]) and isv(h[2]) and h[1]!=h[2] and body==h[1]: return 'keep'
    raise Refuse('p7-c fold function %s not whitelisted'%S(fn))
def fold_joins(body,b,pool,kb,gb,els):
    if not body: yield b,gb,els; return
    p=body[0]
    if is_compute(p):
        nb=compute_bind(p,b)
        if nb is not None: yield from fold_joins(body[1:],nb,pool,kb,gb+[sub(p,nb)],els)
        return
    if is_fold(p):
        _,pat,var,init,fn,_,res=p; pat2=sub(pat,b); fk=fold_fn(fn)
        conj=list(pat2[1:]) if isinstance(pat2,tuple) and pat2[0]=='And' and len(pat2)>2 else [pat2]
        if P5 and any(unify_any(cj,x) for cj in conj for x in margs(kb)): raise Refuse('p7-c fold over marginal projections '+S(pat2))
        vals=[]; used=[]; sols=[]
        for sb in joins(conj,{},pool):
            sols.append(sb)
            for a2 in [sub(cj,sb) for cj in conj]:
                if hasv(a2): raise Refuse('p7-c unbound fold element '+S(a2))
                ds=der[kb].get(a2,[]); npf=(1 if a2 in KB[kb]['facts'] else 0)+len(ds)
                if npf!=1 or any(d[0]!='mp' for d in ds): raise Refuse('p7-c fold element with %d proofs: %s'%(npf,S(a2)))
                used.append(a2)
            vals.append(sub(sub(var,b),sb))
        if fk=='+':
            acc=num(init); xs=[num(v) for v in vals]
            if acc is None or None in xs: raise Refuse('p7-c non-numeric fold over '+S(pat2))
            if (type(acc) is float or float in map(type,xs)) and not exact_grain([acc]+xs): raise Refuse('p7-c float fold order '+S(pat2))
            for v in xs: acc=acc+v
            tot=fmtnum(acc)
        else:
            if type(init) is not str: raise Refuse('p7-c fold init '+S(init))
            tot=init
        nb=match(res,tot,b)
        if P2C: FOLDG[(kb,S(pat2))]=[tuple(sub(cj,sb) for cj in conj) for sb in sols]
        if nb is not None: yield from fold_joins(body[1:],nb,pool,kb,gb+[('foldall-cpu',S(pat2))],els+used)
        return
    for a in cands(sub(p,b),pool):
        nb=match(p,a,b)
        if nb is not None: yield from fold_joins(body[1:],nb,pool,kb,gb+[a],els)
def eval_folds(kb,FR):
    pool=list(AT[kb]); res=[]
    for r in FR:
        for b,gb,els in fold_joins(r['parts'],{},pool,kb,[],[]):
            h=sub(r['head'],b)
            if hasv(h): raise Refuse('p7-c unbound fold result '+S(h))
            res.append((h,r,tuple(gb),tuple(els)))
    return res
# p2c item 5 (stratified ground_fold). The legacy loop re-grounds the whole non-fold closure from scratch on every round
# (ground_base(D0 + this round's fold results)), up to |fold rules| + 2 rounds. Here the closure is grounded once, and a
# round's new fold results are first tried as a semi-naive delta against it (fold_feeds): if no non-fold rule, inversion
# or projection can use them (the usual case: a fold result is a leaf, or a guard such as NotEqual blocks it), the closure
# with them is exactly the old one plus the results, and fold_splice inserts them in the positions the legacy loop gives
# them (D key order, derivation list order, atom insertion order), so the export stays byte-identical. Only when the
# delta derives something (fold-on-fold through a rule) is the closure re-grounded, as before. The fold rules are then
# re-evaluated only if a new result can match a fold rule's part (fold_reads). Refusals (no fixpoint, the cycle check
# below) are unchanged. K3_FOLD_STRAT=0: the legacy loop.
FOLD_STRAT=os.environ.get('K3_FOLD_STRAT','1')=='1'
def unify_any(x,y):
    # (p2c: defined before the module-level grounding loop, which fold_graph runs in)
    # x, y patterns with variables (renamed apart): do they share an instance? (cheap: same head/arity, constants agree)
    if isv(x) or isv(y): return True
    if isinstance(x,tuple) and isinstance(y,tuple): return len(x)==len(y) and all(unify_any(a,b) for a,b in zip(x,y))
    return x==y
def fold_item(o): return (o[0],o[1]['nm'],tuple(o[2]))
def fold_feeds(kb,k,BR,heads,An):
    # can the non-fold closure An (grounded with rules BR) use any of these fold results?
    new=[h for h in heads if h not in An]; old=[h for h in heads if h in An]
    def cons(h):
        for r in BR:
            if any(unify_any(p,h) for p in r['parts']) or (r['kind'] in ('one','or') and unify_any(r['head'],h)): return True
        return isinstance(h,tuple) and h[:1]==('Or',)
    # an existing atom moved to a seed position changes the join order of any rule that reads it
    if any(cons(h) for h in old): return True
    if not new: return False
    pool=list(An)+new; delta=set(new)
    for h in new:
        if isinstance(h,tuple) and h[:1]==('Or',): return True
    for o in An:
        if isinstance(o,tuple) and o[:1]==('Or',) and len(o)==3 and (o[1] in delta or o[2] in delta): return True
    for r in BR:
        if r['kind'] in ('kex','eres'):
            if any(unify_any(p,h) for p in r['parts'] for h in new): return True
            continue
        if r['kind']=='ex':
            if any(match(r['parts'][0],h,{}) is not None for h in new): return True
            continue
        for _ in joins(r['parts'],{},pool,delta,False): return True
        if r['kind'] in ('one','or') and any(match(r['head'],h,{}) is not None for h in new): return True
    return False
def fold_reads(FR,heads):
    # can a fold rule's body (its non-fold parts, its fold patterns' conjuncts) match one of these atoms?
    for r in FR:
        for p in r['parts']:
            if is_compute(p): continue
            if is_fold(p):
                pat=p[1]; ps=list(pat[1:]) if isinstance(pat,tuple) and pat[0]=='And' and len(pat)>2 else [pat]
            else: ps=[p]
            if any(unify_any(q,h) for q in ps for h in heads): return True
    return False
def fold_splice(kb,k,D0,G,seed,Dg,Ag):
    # der/AT as ground_base(D0 + seed) builds them, from the closure (Dg, Ag) grounded with D0 + G (G a subsequence of
    # seed whose other items feed nothing): D keys = D0 keys, seed heads, then the iteration keys; each list = D0 entries,
    # every seed derivation (seed order), then the iteration derivations; atoms = facts, P5 conjuncts, D0 keys + seed heads,
    # then the closure's atoms in order
    D0=D0 or {}; ng={}
    for h,r,gb,_ in G: ng[h]=ng.get(h,0)+1
    D={h:list(v) for h,v in D0.items()}
    for h,r,gb,_ in seed: D.setdefault(h,[]).append(('mp',r,list(gb),None))
    head=list(D)
    for h,v in Dg.items(): D.setdefault(h,[]).extend(v[len(D0.get(h,()))+ng.get(h,0):])
    atoms=OSet.fromkeys(k['facts'])
    if P5:
        for a in list(k['facts']):
            if isinstance(a,tuple) and len(a)>2 and a[0]=='And' and not k['facts'][a][0].startswith('hyp'):
                for x in a[1:]:
                    if not hasv(x): atoms.add(x)
    for h in head: atoms.add(h)
    for a in Ag: atoms.add(a)
    der[kb]=D; AT[kb]=atoms
def subseq(G,seed):
    it=iter(map(fold_item,seed)); return all(any(x==y for y in it) for x in map(fold_item,G))
FSTAT={'full':0,'splice':0,'eval':0,'eval_skip':0}
def ground_fold(kb,k,D0):
    FR=[r for r in k['rules'] if fold_rule(r)]; BR=[r for r in k['rules'] if not fold_rule(r)]; outs=[]
    key=lambda o: sorted((S(h),r['nm'],S(gb)) for h,r,gb,_ in o)
    if not FOLD_STRAT:
        for rnd in range(len(FR)+2):
            D={h:list(v) for h,v in (D0 or {}).items()}
            for h,r,gb,_ in outs: D.setdefault(h,[]).append(('mp',r,list(gb),None))
            ground_base(kb,k,D,BR); new_outs=eval_folds(kb,FR)
            if key(new_outs)==key(outs): outs=new_outs; break
            outs=new_outs
        else: raise Refuse('p7-c fold values reach no fixpoint (cyclic folds)')
    else:
        G=None; Dg=Ag=None; cur=None
        for rnd in range(len(FR)+2):
            seed=outs
            if G is not None and subseq(G,seed):
                gi=set(map(fold_item,G)); ex=[o for o in seed if fold_item(o) not in gi]
                heads=[o[0] for o in ex]
                if not fold_feeds(kb,k,BR,heads,Ag):
                    fold_splice(kb,k,D0,G,seed,Dg,Ag); FSTAT['splice']+=1
                    if fold_reads(FR,[o[0] for o in seed if cur is None or fold_item(o) not in cur]): new_outs=eval_folds(kb,FR); FSTAT['eval']+=1
                    else: new_outs=outs; FSTAT['eval_skip']+=1   # no fold rule can see the new results: same evaluation
                    cur=set(map(fold_item,seed))
                    if key(new_outs)==key(outs): outs=new_outs; break
                    outs=new_outs; continue
            D={h:list(v) for h,v in (D0 or {}).items()}
            for h,r,gb,_ in seed: D.setdefault(h,[]).append(('mp',r,list(gb),None))
            ground_base(kb,k,D,BR); FSTAT['full']+=1; G=list(seed); Dg=der[kb]; Ag=AT[kb]; cur=set(map(fold_item,seed))
            new_outs=eval_folds(kb,FR); FSTAT['eval']+=1
            if key(new_outs)==key(outs): outs=new_outs; break
            outs=new_outs
        else: raise Refuse('p7-c fold values reach no fixpoint (cyclic folds)')
        if os.environ.get('K3_FOLD_TRACE'): sys.stderr.write('FOLDSTAT %s %r\n'%(kb,FSTAT))
    # (review 1 finding 1: at the fixpoint, outs is the last round's evaluation, so its element lists are the ones counted
    # against the final closure, including a fold's own result when it matches its pattern.)
    # cycle check: no fold may count an element whose derivation uses that fold's own result. A fold rule's derivation
    # records a foldall-cpu marker in place of its elements, so its dependence goes through FE (the elements it counted),
    # not through d[2] (review 1 finding 1: a cycle through a second fold was missed).
    fnm=set(r['nm'] for r in FR); FD={}; ch=True; FE={}
    for h,r,gb,els in outs: FE.setdefault((h,r['nm'],tuple(gb)),[]).extend(els)
    while ch:
        ch=False
        for a,ds in der[kb].items():
            s=set(FD.get(a,()))
            for d in ds:
                if d[0]=='mp' and isinstance(d[1],dict) and d[1]['nm'] in fnm:
                    s.add(d[1]['nm'])
                    for e2 in FE.get((a,d[1]['nm'],tuple(d[2])),()): s|=FD.get(e2,set())
                for g2 in d[2]: s|=FD.get(g2,set())
            if s!=FD.get(a,set()): FD[a]=s; ch=True
    for h,r,gb,els in outs:
        for e2 in els:
            if r['nm'] in FD.get(e2,()): raise Refuse('p7-c fold-on-fold cycle through '+S(e2))
    # work measure for the budget floor: a fold result costs the chainer the sub-search over its elements' derivations
    for h,r,gb,els in outs:
        seen=set(); st=list(els)
        while st:
            a=st.pop()
            if a in seen: continue
            seen.add(a)
            for d in der[kb].get(a,[]): st+=[g2 for g2 in d[2] if isinstance(g2,tuple) and g2[:1]!=('foldall-cpu',)]
        FOLDW[(kb,h)]=FOLDW.get((kb,h),0)+len(seen)
def kbref_hits(kb,pat):
    # after a P7 refusal in a KB: queries that may use a Compute/FoldAll rule fall back
    rs=KB[kb]['rules']; T2=[r['head'] for r in rs if comp_rule(r)]; ch=True
    while ch:
        ch=False
        for r in rs:
            if r['head'] not in T2 and any(unify_any(p,h) for p in r['parts'] for h in T2): T2.append(r['head']); ch=True
    ps=list(pat[1:]) if isinstance(pat,tuple) and pat and pat[0]=='And' else [pat]
    return any(unify_any(p,h) for p in ps for h in T2)
def joins(body,b,pool,delta=None,hn=True):
    # semi-naive (sc-p1 Do 2a): with delta, only joins using >=1 atom new since the last round; same order as naive
    if not body: yield b; return
    if P7_ON[0] and is_compute(body[0]):
        # p2b P7 (a): a Compute part binds its result; it consumes no atom
        if len(body)==1 and not hn: return
        nb=compute_bind(body[0],b)
        if nb is not None: yield from joins(body[1:],nb,pool,delta,hn)
        return
    last=len(body)==1
    for a in cands(sub(body[0],b),pool):
        nw=hn or a in delta
        if last and not nw: continue
        nb=match(body[0],a,b)
        if nb is not None: yield from joins(body[1:],nb,pool,delta,nw)
der={}; AT={}; LIFT={}; NOFOLD=(0.5,1e-06)
P9=os.environ.get('K3_P9','1')=='1'; P9_MAX=int(os.environ.get('K3_P9_MAX','64'))
def p9_pat(t): return P9 and not (isinstance(t,tuple) and t and t[0]=='Inheritance')
def inv_rates_ok(kb,r,ga,a):
    # before p2a: both base rates had to be stored (set-base-rate) or Inheritance member folds. P9 adds: a CTV rule
    # with one antecedent may fold the rate of a non-Inheritance pattern over that pattern's proofs (op F)
    if br(kb,ga) is not None and br(kb,a) is not None: return True
    if not (r['ctv'] and r['kind']=='one'): return False
    return (br(kb,ga) is not None or p9_pat(r['ant'])) and (br(kb,a) is not None or p9_pat(r['head']))
class OSet(dict):
    # insertion-ordered set: pool=list(atoms) must not depend on PYTHONHASHSEED (sc-p1 acceptance 8)
    def add(self,x): self[x]=None
def ground_base(kb,k,D0=None,rules=None):
    atoms=OSet.fromkeys(k['facts']); D=D0 or {}; seen=set()
    if P5:
        # p2b P5: every conjunct of a stored And fact is provable (marginal projection), so it can feed rules
        for a in list(k['facts']):
            if isinstance(a,tuple) and len(a)>2 and a[0]=='And' and not k['facts'][a][0].startswith('hyp'):
                for x in a[1:]:
                    if not hasv(x): atoms.add(x)
    for h in list(D): atoms.add(h)
    prev=set()
    for it in range(30):
        ch=False; pool=list(atoms); delta=set(pool)-prev; prev=set(pool)
        for r in (k['rules'] if rules is None else rules):
            if r['kind'] in ('kex','eres'):
                idx={x:i for i,x in enumerate(k['facts'])}; cj=[]
                for b in joins(r['parts'],{},pool):
                    cc=sub(r['xbody'],b)
                    if not hasv(cc) and cc not in cj: cj.append(cc)
                cj.sort(key=lambda cc: max(idx.get(p,10**9) for p in (cc[1:] if cc[0]=='And' else [cc])))
                gb=cj
                if r['kind']=='eres': gb=[('ExistentialClaim',sub(r['xbody'],{v:('exists-slot',str(i)) for i,v in enumerate(r['xvars'])}))]+cj
                h=r['head']; mine=lambda d: isinstance(d[1],dict) and d[1]['nm']==r['nm']
                old=[d for d in D.get(h,[]) if mine(d)]
                if not old: D.setdefault(h,[]).append((r['kind'],r,gb,None)); atoms.add(h); ch=True
                elif old[0][2]!=gb: D[h]=[d for d in D[h] if not mine(d)]+[(r['kind'],r,gb,None)]; ch=True
                continue
            if r['kind']=='ex':
                for a in cands(r['parts'][0],pool):
                    if a not in delta: continue
                    b=match(r['parts'][0],a,{})
                    if b is None: continue
                    h=sub(r['head'],b)
                    if hasv(h): continue
                    e=[d for d in D.get(h,[]) if d[0]=='ex' and d[1]['nm']==r['nm']]
                    if not e: D.setdefault(h,[]).append(('ex',r,[a],None)); atoms.add(h); ch=True
                    elif a not in e[0][2]: e[0][2].append(a); ch=True
                continue
            for b in joins(r['parts'],{},pool,delta,False):
                gb=tuple(sub(x,b) for x in r['parts']); h=sub(r['head'],b)
                if hasv(h) or hasv(gb) or ('mp',r['nm'],gb) in seen: continue
                seen.add(('mp',r['nm'],gb)); D.setdefault(h,[]).append(('mp',r,list(gb),sub(r['ant'],b))); atoms.add(h); ch=True
            if r['kind'] in ('one','or'):
                for a in cands(r['head'],pool):
                    if a not in delta: continue
                    b=match(r['head'],a,{})
                    if b is None: continue
                    ga=sub(r['ant'],b)
                    if hasv(ga) or ('inv',r['nm'],a) in seen or not inv_rates_ok(kb,r,ga,a): continue
                    seen.add(('inv',r['nm'],a)); D.setdefault(ga,[]).append(('inv',r,[a],ga)); atoms.add(ga); ch=True
        for o in pool:
            if isinstance(o,tuple) and o[0]=='Or' and len(o)==3:
                for i in (0,1):
                    x,y=o[1+i],o[2-i]
                    if y in atoms and ('proj',o,i) not in seen:
                        seen.add(('proj',o,i)); D.setdefault(x,[]).append(('proj',i,[o,y],None)); atoms.add(x); ch=True
        if not ch: break
    der[kb]=D; AT[kb]=atoms
def ground(kb,k,D0=None):
    if not P7_ON[0] or not any(comp_rule(r) for r in k['rules']): return ground_base(kb,k,D0)
    D1={h:list(v) for h,v in D0.items()} if D0 else None
    try:
        if any(fold_rule(r) for r in k['rules']): ground_fold(kb,k,D0)
        else: ground_base(kb,k,D0)
    except Refuse as e:
        # p2b P7: a refused Compute/FoldAll rule; re-ground without P7 (p2a behaviour), its dependent queries fall back
        KBREF[kb]=str(e); P7_ON[0]=False
        try: ground_base(kb,k,D1)
        finally: P7_ON[0]=True
for kb,k in list(KB.items()): ground(kb,k)
HYP='HYP*'
import os
SHAPE_ALL=os.environ.get('K3_SHAPE_ALL','1')=='1'
def hasx(x,v): return x==v or (isinstance(x,tuple) and any(hasx(y,v) for y in x))
def subx(x,v): return HYP if x==v else (tuple(subx(y,v) for y in x) if isinstance(x,tuple) else x)
def shape(kb,subj):
    key=kb+'#'+S(subj)
    if key in KB: return key
    k=KB[kb]; F={('Inheritance',HYP,subj):('hyp',1.0,1.0)}; D={}; L=set()
    for a,(nm,sv,cv) in k['facts'].items():
        if isinstance(a,tuple) and a[0]=='Inheritance' and len(a)==3 and a[1]==subj: D.setdefault(('Inheritance',HYP,a[2]),[]).append(('mii',(nm,sv,cv),[('Inheritance',HYP,subj)],None))
        elif isinstance(a,tuple) and hasx(a,subj): r=subx(a,subj); F[r]=(nm,sv,cv); L.add(r)
        elif not hasv(a) and not (isinstance(a,tuple) and a[0]=='Inheritance' and len(a)==3): F[a]=(nm,sv,cv)
        elif SHAPE_ALL: F[a]=(nm,sv,cv)
    R2=list(k['rules'])
    for a,(nm,sv,cv) in k['facts'].items():
        if isinstance(a,tuple) and a[0]=='Inheritance' and len(a)==3 and a[1]!=subj and not hasv(a):
            an=('Inheritance','$x',a[1]); R2.append(dict(nm='ii:'+nm,kind='one',ant=an,parts=[an],head=('Inheritance','$x',a[2]),ctv=None,stv=(sv,cv)))
    KB[key]={'facts':F,'rules':R2,'br':k['br'],'base':kb,'subj':subj}; LIFT[key]=L; ground(key,KB[key],D); return key
out=[]; mp=[]; ids={}; ev={}; busy=set(); qs=[]; qm=[]
# p4b cycle-cut memo. node(kb,a) stands for the proofs of a that repeat no goal of the demand stack (busy), as the
# chainer's cycle check builds them. A node built while a busy key K was cut is valid only where K is still busy, and a
# node whose proofs pass through a key is not valid where that key is busy (the proof would repeat a goal on its path).
# MEMO[key] = [(D, U, node, srcs)] in build order: D = the busy keys its construction cut (its own key excluded; a cut in
# a derivation that was then skipped counts too, since without the cut it might not be skipped), U = the keys of the
# node() results its sources hang on (its own key included: UOF of each node() result reached below its sources through
# nodes built in this call; Uk in the code). Reused only if D <= busy and U is disjoint from busy; then a rebuild would
# cut D, and nothing its proofs use, so it would build the same proofs. DEP = one D accumulator per open node() call.
MEMO={}; DEP=[set()]; UOF={}
def ukeys(i,acc):
    if i in UOF: acc|=UOF[i]; return
    for k in kids(i): ukeys(k,acc)
def new(line,e,lab):
    i=len(out); out.append(line.replace('@',str(i))); ev[i]=e; mp.append('%d %s'%(i,lab)); return i
def U(ch): return set().union(*[ev[c] for c in ch])
class tv_order:
    # CTV modus ponens TV (same float ops as tvf3.h MP / bench/s2/inproc/tv_order.py), for the P9 fold order
    mn=staticmethod(lambda a,b: a if a<b else b); mx=staticmethod(lambda a,b: a if a>b else b)
    @staticmethod
    def iv(s,c): cs=tv_order.mx(0.000001,tv_order.mn(0.999999,s)); return (cs*(1.0-cs))/(((c*800)/(1-tv_order.mn(c,0.9999)))+1.0)
    @staticmethod
    def cv(s,V):
        if V<=0.0: return 0.9999
        cs=tv_order.mx(0.000001,tv_order.mn(0.999999,s)); maxvar=cs*(1.0-cs); v=tv_order.mn(V,maxvar); nB=maxvar/v-1.0; return tv_order.mx(0.000001,nB/(nB+800.0))
    @staticmethod
    def MP(a,p,n):
        as_,ac=a; Va=tv_order.iv(p[0],p[1]); Vna=tv_order.iv(n[0],n[1]); Vz=tv_order.iv(as_,ac); sB=(p[0]*as_)+(n[0]*(1.0-as_))
        VarsB=((as_*as_)*Va)+((((1.0-as_)*(1.0-as_))*Vna)+((((p[0]-n[0])*(p[0]-n[0]))*Vz)+(Vz*(Va+Vna))))
        return ((p[0]*a[0])+(n[0]*(1-a[0])), tv_order.cv(sB,VarsB))
REFUSE=[]; FCACHE=set()
def fsum(seq):
    w=0.0; c=0.0
    for sv,cv in seq: w=w+(sv*cv); c=c+cv
    return (w,c)
P9_BMIN=int(os.environ.get('K3_P9_BMIN','100')); P9_BPER=int(os.environ.get('K3_P9_BPER','4'))
P9_DP=int(os.environ.get('K3_P9_DP','200000'))
def order_free(ft):
    # (b), review 1 finding 1: the fold's (wsum, csum) must not depend on the order the chainer meets its children.
    # Proven one of two ways, else refused:
    # (1) exact grain: every term (s*c and c, as the fold computes them) is a multiple of 2^-e and the sum of magnitudes
    #     is < 2^(53-e): every partial sum in every order is exact, so all orders agree.
    # (2) exhaustive: a left fold's state after a prefix depends only on the prefix's ORDER, but the set of states
    #     reachable for a sub-multiset is closed under extension, so we enumerate, for every sub-multiset of the distinct
    #     terms, the set of (wsum, csum) reachable by some order of it (DP over count vectors). All orders agree iff the
    #     full multiset's set has one element. Refused if the DP exceeds K3_P9_DP set entries.
    from fractions import Fraction
    if len(ft)<=1: return True
    ok=True
    for col in ([sv*cv for sv,cv in ft],[cv for sv,cv in ft]):
        fr=[Fraction(x) for x in col]; g=max(f.denominator for f in fr)
        if sum(abs(f) for f in fr)*g>=2**53: ok=False
    if ok: return True
    from collections import Counter
    from itertools import product
    cnt=Counter(ft); vals=list(cnt); mx=[cnt[v] for v in vals]
    reach={tuple(0 for _ in vals):{(0.0,0.0)}}; used=1
    for tot in range(1,len(ft)+1):
        nxt={}
        for key,st in reach.items():
            for i,(sv,cv) in enumerate(vals):
                if key[i]==mx[i]: continue
                k2=key[:i]+(key[i]+1,)+key[i+1:]; d=nxt.setdefault(k2,set())
                for w,c in st: d.add((w+(sv*cv),c+cv))
        used+=sum(len(v) for v in nxt.values())
        if used>P9_DP: return False
        reach=nxt
    return len(reach[tuple(mx)])==1
def p9_side(kb,pat,ga,stored,inst):
    # one base rate of a P9 inversion: (node, proof label) or None (REFUSE gets the reason, the query falls back)
    if stored is not None: return (new('L @ %r %r'%stored,set(),'cpu'),br_prov(kb,inst))
    k=KB[kb]
    # (e) a compileadd the exporter cannot model (e.g. BiImplication) may add proofs of the goal or of the pattern
    if k.get('drop'): REFUSE.append('p9-e unmodelled compileadd in kb '+S(pat)); return None
    if any(unify_any(x,pat) for x in k.get('scbr',())): REFUSE.append('p9-a store-computed-base-rate '+S(pat)); return None
    F=k['facts']; fi={a:i for i,a in enumerate(F)}
    facts=[(a,F[a]) for a in F if a!=ga and match(pat,a,{}) is not None]; dv=[]
    for a in AT[kb]:
        if a==ga or match(pat,a,{}) is None: continue
        for kind,r2,gb,_ in der[kb].get(a,[]):
            if kind=='inv': continue
            if kind!='mp' or not isinstance(r2,dict) or not r2['ctv'] or len(gb)!=1: REFUSE.append('p9-shape '+kind+' '+S(a)); return None
            q=gb[0]
            if q==ga or (q not in F and any(d[0]=='inv' for d in der[kb].get(q,[]))): continue
            if q not in F or any(d[0]!='inv' for d in der[kb].get(q,[])): REFUSE.append('p9-shape premise '+S(q)); return None
            P,N=r2['ctv']; dv.append((tv_order.MP(F[q][1:],P,N),fi[q],r2,q))
    dv.sort(key=lambda x:(-x[0][0],x[1]))
    # (b) order determinacy: fact partial sums equal in any order; each tie group of derived proofs has one TV
    # tie first: a tie group's order also fixes the proof text, which order_free (sums only) does not cover
    for i in range(1,len(dv)):
        if dv[i][0][0]==dv[i-1][0][0] and dv[i][0]!=dv[i-1][0]: REFUSE.append('p9-b tie '+S(pat)); return None
    ft=[v[1:] for a,v in facts]+[tuple(d[0][:2]) for d in dv]
    if not order_free(ft):
        if os.environ.get('K3_P9_TRACE'): sys.stderr.write('P9B %d %r\n'%(len(ft),sorted(set(ft))[:6]))
        REFUSE.append('p9-b fact order '+S(pat)); return None
    n=len(facts)+len(dv)
    if n==0: REFUSE.append('p9-empty '+S(pat)); return None
    if n>P9_MAX: REFUSE.append('p9-c size %d '%n+S(pat)); return None
    # (c) budget, review 1 finding 2: below some budget the chainer stops inside the fold and answers a PARTIAL fold
    # (bench/sc-cov/budget_sweep: budgets 1..128 on the 6 P9 files; partial/none up to 32, full from 64 for every P9
    # query, n <= 26). Route only when the query's literal budget >= max(K3_P9_BMIN, K3_P9_BPER * n); else fall back.
    b=BUD[tests_q[-1]] if tests_q and tests_q[-1]<len(BUD) else None
    bi=int(b) if isinstance(b,str) and b.isdigit() else None
    if bi is None or bi<max(P9_BMIN,P9_BPER*n): REFUSE.append('p9-c budget %s n=%d '%(b,n)+S(pat)); return None
    if os.environ.get('K3_P9_TRACE'): sys.stderr.write('P9N %d %d %d %s\n'%(len(tests_q),len(facts),len(dv),S(pat)))
    ch=[new('L @ %r %r'%v[1:],{v[0]},v[0]) for a,v in facts]; nm=[v[0] for a,v in facts]
    for tv,_,r2,q in dv:
        l=new('L @ %r %r'%F[q][1:],{F[q][0]},F[q][0]); P,N=r2['ctv']
        ch.append(new('M @ %d %r %r %r %r'%((l,)+P+N),{F[q][0],'rule:'+r2['nm']},'by '+r2['nm'])); nm.append('(by %s %s)'%(r2['nm'],F[q][0]))
    ck=(k.get('gen'),S(pat)); hit=ck in FCACHE; FCACHE.add(ck)
    return (new('F @ %d %s'%(len(ch),' '.join(map(str,ch))),U(ch),'fold'),'cpu' if hit else '(foldall-proof %s)'%' '.join(nm))
def node(kb,a):
    key=(kb,a)
    if key in busy: DEP[-1].add(key); return None
    for D,Uk,i,sr in MEMO.get(key,()):
        if D<=busy and busy.isdisjoint(Uk):
            DEP[-1].update(D)
            if sr is not None: SRCS[key]=list(sr)
            return i
    busy.add(key); src=[]; F=KB[kb]['facts']
    if P7_ON[0] and (is_compute(a) or (isinstance(a,tuple) and a[:1]==('foldall-cpu',))):
        # p2b P7 (b), (c): a cpu premise (Compute, or a FoldAll evaluated at export) is an AND part with TV (1, 1)
        busy.discard(key); i=new('L @ 1.0 1.0',set(),'cpu'); ids[key]=i; UOF[i]=frozenset([key]); MEMO.setdefault(key,[]).append((frozenset(),UOF[i],i,None)); mp[i]+=' = '+S(a); USED57[0]=True; N57.add(i)
        if P2C and a[:1]==('foldall-cpu',): CPUF.append((i,kb,a[1]))
        return i
    DEP.append(set())
    if a in F: nm,s,c=F[a]; src.append(new('L @ %r %r'%(s,c),set() if nm.startswith('hyp') else {nm},nm))
    if a not in F and isinstance(a,tuple) and a[0] in ('And','Or') and len(a)>2:
        ch=[node(kb,x) for x in a[1:]]
        if None not in ch: src.append(new('%s @ %d %s'%(OPA if a[0]=='And' else OPB,len(ch),' '.join(map(str,ch))),U(ch),'connective'))
    for d in der[kb].get(a,[]):
        kind,r,gb,ga=d
        ch=[node(kb,g) for g in gb]
        if None in ch: continue
        e=U(ch)
        if kind!='proj':
            try: rn=r['nm'] if isinstance(r,dict) else (r[0] if isinstance(r,(tuple,list)) else r)
            except Exception: rn=repr(r)
            e=e|{'rule:'+str(rn)}
        if kind=='mii':
            bb=br(kb,a)
            if bb is None: unsup.add('mii-no-base '+S(a)); continue
            ba=fold_br(KB[kb].get('base',kb),('Inheritance','$x',KB[kb].get('subj'))) or NOFOLD; src.append(new('C @ %d %r %r %r %r %r %r'%((ch[0],)+ba+bb+(r[1],r[2])),e,'mii '+r[0])); continue
        if kind=='mp' and any(g in LIFT.get(kb,()) for g in gb):
            lc=[c for g,c in zip(gb,ch) if g in LIFT[kb]]+[c for g,c in zip(gb,ch) if g not in LIFT[kb]]
            if not any(hasx(g,HYP) for g in gb if g not in LIFT[kb]):
                hn=node(kb,('Inheritance',HYP,KB[kb].get('subj')))
                if hn is not None: lc.append(hn)
            x=lc[0] if len(lc)==1 else new('A @ %d %s'%(len(lc),' '.join(map(str,lc))),e,'lift-and')
            P=r['ctv'][0] if r['ctv'] else r['stv']
            src.append(new('M @ %d %r %r 0.0 1.0'%((x,)+P),e,'lift '+r['nm'])); continue
        if kind=='kex':
            x=new('O @ %d %s'%(len(ch),' '.join(map(str,ch))),e,'or-fold'); P,N=r['ctv']; src.append(new('M @ %d %r %r %r %r'%((x,)+P+N),e,'by '+r['nm'])); continue
        if kind=='eres':
            o=new('O @ %d %s'%(len(ch)-1,' '.join(map(str,ch[1:]))),U(ch[1:]),'or-fold'); p=new('P @ %d %d'%(ch[0],o),e,'eres'); P,N=r['ctv']; src.append(new('M @ %d %r %r %r %r'%((p,)+P+N),e,'by '+r['nm'])); continue
        if kind=='proj': src.append(new('P @ %d %d'%(ch[0],ch[1]),e,'proj %d'%r)); continue
        if kind=='ex': x=new('O @ %d %s'%(len(ch),' '.join(map(str,ch))),e,'or-fold')
        elif len(ch)==1: x=ch[0]
        else: x=new('%s @ %d %s'%(OPA if r['kind']=='and' else OPB,len(ch),' '.join(map(str,ch))),e,r['kind'])
        if kind=='inv':
            ba,bb=br(kb,ga),br(kb,gb[0])
            if ba is None or bb is None:
                # p2a P9: at least one rate folded over the pattern's proofs (op F), inversion with node rates (op U)
                fa=p9_side(kb,r['ant'],ga,ba,ga); fb=fa and p9_side(kb,r['head'],ga,bb,gb[0])
                if not fb: continue
                P,N=r['ctv']; src.append(new('U @ %d %d %d %r %r %r %r'%((x,fa[0],fb[0])+P+N),e|ev[fa[0]]|ev[fb[0]],'inverted %s with %s %s'%(r['nm'],fa[1],fb[1]))); continue
            wl='inverted %s with %s %s'%(r['nm'],br_prov(kb,ga),br_prov(kb,gb[0]))
            if r['ctv']: P,N=r['ctv']; src.append(new('V @ %d %r %r %r %r %r %r %r %r'%((x,)+ba+bb+P+N),e,wl))
            else: src.append(new('W @ %d %r %r %r %r %r %r'%((x,)+ba+bb+r['stv']),e,wl))
        elif r['ctv']: P,N=r['ctv']; src.append(new(OPM+' @ %d %r %r %r %r'%((x,)+P+N),e,'by '+r['nm']))
        else:
            ba,bb=br(kb,ga),br(kb,a)
            if bb is None: bb=(0.0,0.0)
            if ba is None: unsup.add('stv-impl-without-base-rate '+r['nm']); continue
            src.append(new('C @ %d %r %r %r %r %r %r'%((x,)+ba+bb+r['stv']),e,'by '+r['nm']))
    if P5:
        if dand(kb).get(a): REFUSE.append('p5-c rule-derived And source of '+S(a))
        else:
            for S_,j in margs(kb).get(a,()):
                x=p5_marginal(kb,a,S_,j)
                if x is not None: src.append(x)
    na=('Not',a)
    if not (isinstance(a,tuple) and a and a[0]=='Not') and na in der[kb]:
        x=node(kb,na)
        if x is not None: src.append(new('G @ 1 %d'%x,ev[x],'negated'))
    SRCS[key]=list(src); busy.discard(key)
    D=DEP.pop(); D.discard(key); DEP[-1].update(D)
    if not src: return None
    if len(src)==1: i=src[0]
    else:
        disj=all(not(ev[x]&ev[y]) for j,x in enumerate(src) for y in src[j+1:])
        i=new('%s @ %d %s'%('R' if disj else 'X',len(src),' '.join(map(str,src))),U(src),'rev')
    Uk={key}
    for s_ in src: ukeys(s_,Uk)
    UOF[i]=Uk=frozenset(Uk)
    ids.setdefault(key,i); MEMO.setdefault(key,[]).append((frozenset(D),Uk,i,list(src))); mp[i]+=' = '+S(a); return i
tests_q=[]
for qi,(kb,pat,exp) in enumerate(tests):
    ids.clear(); MEMO.clear(); DEP[:]=[set()]; UOF.clear(); REFUSE.clear(); tests_q.append(qi); SRCS.clear(); USED57[0]=False; CPUF.clear()
    if kb in KBREF and kbref_hits(kb,pat): REFUSE.append(KBREF[kb])
    if kb not in KB: unsup.add('query-kb '+kb); ans=[]
    elif isinstance(pat,tuple) and pat[0]=='Implication' and len(pat)==3:
        def VS(x): return {x} if isv(x) else (set().union(*[VS(y) for y in x]) if isinstance(x,tuple) and x else set())
        bnd={v:HYP for v in VS(pat[1])}; ant=sub(pat[1],bnd); con=sub(pat[2],bnd); ans=[]
        for tag,sv in (('pos',1.0),('neg',0.0)):
            key=kb+'#'+tag+S(ant); F2=dict(KB[kb]['facts']); F2[ant]=('hyp'+tag,sv,1.0)
            KB[key]={'facts':F2,'rules':KB[kb]['rules'],'br':KB[kb]['br'],'base':kb}; ground(key,KB[key]); x=node(key,con)
            if x is not None: ans.append(x)
    elif isinstance(pat,tuple) and pat[0]=='Inheritance' and len(pat)==3 and not hasv(pat[1]) and not hasv(pat[2]):
        sk=shape(kb,pat[1]); x=node(sk,('Inheritance',HYP,pat[2])); ans=[x] if x is not None else []
    elif P5 and isinstance(pat,tuple) and pat[0]=='And' and len(pat)>2:
        try: ans=solve_and(kb,pat)
        except Refuse as e: REFUSE.append(str(e)); ans=[]
    else:
        ans=[node(kb,a) for a in sorted(AT[kb] if not P5 else p5_atoms(kb),key=S) if match(pat,a,{}) is not None]
        if not ans and not hasv(pat): ans=[node(kb,pat)]
    ans=[x for x in ans if x is not None]
    if USED57[0] and ans and not REFUSE and any(needs_floor(x) for x in ans):
        w57=len(ids)+sum(FOLDW.get(k2,0) for k2 in ids); b57=BUD[qi] if qi<len(BUD) else None
        if os.environ.get('K3_P57_TRACE'): sys.stderr.write('P57W %d w=%d budget=%s\n'%(qi,w57,b57))
        if not (isinstance(b57,str) and b57.isdigit() and int(b57)>=P57_BMIN+P57_BPER*w57): REFUSE.append('p57-c budget %s < %d + %d*%d'%(b57,P57_BMIN,P57_BPER,w57))
    if REFUSE: sys.stderr.write('REFUSED %d %s\n'%(qi,REFUSE[0])); ans=[]
    if P2C and ans and CPUF:
        # p2c (proof form): a FoldAll cpu premise prints (foldall-proof E1 .. En) over the proofs of the elements it counted
        # (an element of an And pattern: (conjunction ..) of its conjuncts' proofs). The element nodes are added after the
        # answer, the floor and the refusals are decided, so they change none of them; the kernel never evaluates them
        # (no root depends on them). Label: 'cpu fold g1 .. gn', each group = comma-joined node ids, in counted order.
        sv=list(REFUSE)
        for i,kb2,ps in list(CPUF):
            gs=FOLDG.get((kb2,ps))
            if not gs: continue
            enc=[]
            for g in gs:
                ns=[node(kb2,e) for e in g]
                if None in ns: enc=None; break
                enc.append(','.join(map(str,ns)))
            lab='cpu fold '+' '.join(enc) if enc is not None else 'cpu fold?'
            mp[i]='%d %s'%(i,lab)+mp[i][len('%d cpu'%i):]
        REFUSE[:]=sv
    qs.append('Q %d %d %s'%(qi,len(ans),' '.join(map(str,ans)))); qm.append('Q %d %s %s exp %s'%(qi,kb,S(pat),exp))
# p4c hash-consing (default on; K3_HASHCONS=0 turns it off): structurally identical nodes become one. Two nodes are
# identical when they have the same op, the same constants (as printed), the same canonical children in the same order,
# and the same map label (full text, so every map consumer sees the same labels); nodes are renumbered in order of first
# occurrence (children still precede parents) and query roots and 'cpu fold' label ids are renamed. Each canonical node
# computes the value of every node it replaces (induction over the order), so every value is bit-identical.
# Mirrored by cpx_exp.c hashcons() byte for byte.
HC_POS={'L':(),'M':(2,),'C':(2,),'V':(2,),'W':(2,),'N':(2,),'U':(2,3,4),'P':(2,3)}
def hashcons(out,mp,qs):
    canon=[0]*len(out); table={}; no=[]; nl=[]
    for i,l in enumerate(out):
        t=l.split(' '); op=t[0]; kp=HC_POS.get(op)
        if kp is None: kp=range(3,3+int(t[2]))
        for p in kp: t[p]=str(canon[int(t[p])])
        lab=mp[i].split(' ',1)[1]; key=(op,' '.join(t[2:]),lab); j=table.get(key)
        if j is None: j=len(no); table[key]=j; t[1]=str(j); no.append(' '.join(t)); nl.append(lab)
        canon[i]=j
    def cpu(lab):
        if not lab.startswith('cpu fold ') or ' = ' not in lab: return lab
        g,rest=lab[len('cpu fold '):].split(' = ',1)
        return 'cpu fold '+' '.join(','.join(str(canon[int(x)]) for x in grp.split(',')) for grp in g.split(' '))+' = '+rest
    nm=['%d %s'%(j,cpu(lab)) for j,lab in enumerate(nl)]
    nq=[]
    for q in qs:
        t=q.split(' '); nq.append(' '.join(t[:3])+' '+' '.join(str(canon[int(x)]) for x in t[3:] if x))
    return no,nm,nq
if os.environ.get('K3_HASHCONS','1')=='1': out,mp,qs=hashcons(out,mp,qs)
print('N %d'%len(out)); print('\n'.join(out+qs)); open(sys.argv[2],'w').write('\n'.join(mp+qm)+'\n')
for u in sorted(unsup): sys.stderr.write('UNSUPPORTED '+u+'\n')
