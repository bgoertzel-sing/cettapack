# export_kb3.py (v2): ground a PeTTaChainer example KB into an op DAG for pln_kernel3.c, per KB.
# Ops: L id s c | A id k c.. (And fold) | B id k c.. (Or connective) | O id k c.. (Or fold from (0,1))
#      M id ch P N (CTV MP) | C id ch a b i (STV impl MP via ImplicationCTV) | V id ch a b P N (MP via Inversion of CTV)
#      W id ch a b i (Inversion of ImplicationCTV) | P id or other (OrProjection) | R/X id k c.. (revision / overlap max-conf)
#      F id k c.. (p2a P9: BaseRateAcc fold, wsum+=s*c, csum+=c -> (wsum/csum, csum/(csum+800)))
#      U id ch fa fb P N (p2a P9: V with node-valued base rates fa, fb)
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
def joins(body,b,pool,delta=None,hn=True):
    # semi-naive (sc-p1 Do 2a): with delta, only joins using >=1 atom new since the last round; same order as naive
    if not body: yield b; return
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
def ground(kb,k,D0=None):
    atoms=OSet.fromkeys(k['facts']); D=D0 or {}; seen=set()
    for h in list(D): atoms.add(h)
    prev=set()
    for it in range(30):
        ch=False; pool=list(atoms); delta=set(pool)-prev; prev=set(pool)
        for r in k['rules']:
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
def unify_any(x,y):
    # x, y patterns with variables (renamed apart): do they share an instance? (cheap: same head/arity, constants agree)
    if isv(x) or isv(y): return True
    if isinstance(x,tuple) and isinstance(y,tuple): return len(x)==len(y) and all(unify_any(a,b) for a,b in zip(x,y))
    return x==y
def node(kb,a):
    key=(kb,a)
    if key in ids: return ids[key]
    if key in busy: return None
    busy.add(key); src=[]; F=KB[kb]['facts']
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
    na=('Not',a)
    if not (isinstance(a,tuple) and a and a[0]=='Not') and na in der[kb]:
        x=node(kb,na)
        if x is not None: src.append(new('G @ 1 %d'%x,ev[x],'negated'))
    busy.discard(key)
    if not src: return None
    if len(src)==1: i=src[0]
    else:
        disj=all(not(ev[x]&ev[y]) for j,x in enumerate(src) for y in src[j+1:])
        i=new('%s @ %d %s'%('R' if disj else 'X',len(src),' '.join(map(str,src))),U(src),'rev')
    ids[key]=i; mp[i]+=' = '+S(a); return i
tests_q=[]
for qi,(kb,pat,exp) in enumerate(tests):
    ids.clear(); REFUSE.clear(); tests_q.append(qi)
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
    else:
        ans=[node(kb,a) for a in sorted(AT[kb],key=S) if match(pat,a,{}) is not None]
        if not ans and not hasv(pat): ans=[node(kb,pat)]
    ans=[x for x in ans if x is not None]
    if REFUSE: sys.stderr.write('REFUSED %d %s\n'%(qi,REFUSE[0])); ans=[]
    qs.append('Q %d %d %s'%(qi,len(ans),' '.join(map(str,ans)))); qm.append('Q %d %s %s exp %s'%(qi,kb,S(pat),exp))
print('N %d'%len(out)); print('\n'.join(out+qs)); open(sys.argv[2],'w').write('\n'.join(mp+qm)+'\n')
for u in sorted(unsup): sys.stderr.write('UNSUPPORTED '+u+'\n')
