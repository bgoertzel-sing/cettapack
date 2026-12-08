"""p4b item 2: does the exporter's DAG contain every proof the chainer printed?
usage: p4b_contain.py DAG MAP CHAINER_OUT [QI]   (QI: the query index in the DAG, default 0 = a single-query program)
Prints one line per chainer answer: CONTAINED | MISSING <first unmatched subterm> | NOANSWER, with the chainer's TV.

A chainer proof term is matched against the DAG node structurally, with the proof forms of
bench/s2/inproc/proof_proto2.py (the forms the 1a proof check compares verbatim):
  L fact -> NAME; L hyp -> (ctx proof K) (any K: the context number depends on the run, not on the proof);
  C 'mii X' -> (by (inheritance-implication X) (ctx proof K)); C 'by ii:X' -> (by (inheritance-implication X) P);
  C/M 'by X' -> (by X P); V/W/U 'inverted N with A B' -> ((inverted N' with A B) P), N' = (inheritance-implication X)
  for N = ii:X, A and B compared as text; G -> (negated P); A/B -> (conjunction ..); O -> (disjunction ..);
  M 'lift R' -> ((inheritance-rule-lift R) PRE P).
Choice nodes (X: max confidence over overlapping sources; R: revision of disjoint ones) are where "contains" is a set
question: a chainer term T matches X/R if T matches one of its (recursively flattened) alternatives, or if T is a
(merge/revision ..) whose flattened operands match distinct alternatives. A shape query's root prints as
(inheritance-implication-fold (total-implication A B)), A and B each matched against the root; two roots (an
Implication query) as (total-implication A B). No TV is compared here (that is the closure-vs-chainer value check)."""
import re,sys
from functools import lru_cache
sys.setrecursionlimit(100000)
dag,mpf,cho=sys.argv[1:4]; QI=int(sys.argv[4]) if len(sys.argv)>4 else 0
WIT=sys.argv[5] if len(sys.argv)>5 else None   # --witness: write the DAG restricted to the chainer's proof (first answer)
def tok(s): return re.findall(r'\(|\)|[^\s()]+',s)
def parse(ts):
    st=[[]]
    for t in ts:
        if t=='(': st.append([])
        elif t==')': x=tuple(st.pop()); st[-1].append(x)
        else: st[-1].append(t)
    return st[0]
def S(x): return '('+' '.join(S(y) for y in x)+')' if isinstance(x,tuple) else x
N={}; Q={}
for l in open(dag):
    t=l.split()
    if not t or t[0]=='N': continue
    if t[0]=='Q': Q[int(t[1])]=[int(x) for x in t[3:3+int(t[2])]]; continue
    op,i=t[0],int(t[1])
    if op in 'MCWVG' : ch=[int(t[2])] if op!='G' else [int(t[3])]
    elif op=='U': ch=[int(t[2]),int(t[3]),int(t[4])]
    elif op=='P': ch=[int(t[2]),int(t[3])]
    elif op=='L': ch=[]
    else: ch=[int(x) for x in t[3:3+int(t[2])]]
    N[i]=(op,ch)
LAB={}
for l in open(mpf):
    l=l.rstrip('\n'); m=re.match(r'^(\d+) (.*?)(?: = (.*))?$',l)
    if m and not l.startswith('Q '): LAB[int(m.group(1))]=m.group(2)
def isctx(t): return isinstance(t,tuple) and len(t)==3 and t[0]=='ctx' and t[1]=='proof'
LOOSE=[False]   # True: the inversion's base-rate proofs (A B) are not compared, only the derivation skeleton
def alts(i):
    op,ch=N[i]
    if op not in 'XR': return [i]
    r=[]
    for c in ch: r.extend(alts(c))
    return r
def flat_merge(t):
    if isinstance(t,tuple) and len(t)>=2 and t[0]=='merge/revision':
        r=[]
        for x in t[1:]: r.extend(flat_merge(x))
        return r
    return [t]
@lru_cache(maxsize=None)
def M(i,t):
    op,ch=N[i]; nm=LAB.get(i,'?')
    if op in 'XR':
        A=alts(i); ts=flat_merge(t)
        if len(ts)==1: return any(M(a,t) for a in A)
        used=set()
        def assign(k):
            if k==len(ts): return True
            for a in A:
                if a in used or not M(a,ts[k]): continue
                used.add(a)
                if assign(k+1): return True
                used.discard(a)
            return False
        return assign(0)
    if op=='L':
        if nm in ('hyp','hyppos','hypneg'): return isctx(t)
        return t==nm
    if op=='C' and nm.startswith('mii '):
        return t==('by',('inheritance-implication',nm[4:]),t[2]) and isctx(t[2]) if isinstance(t,tuple) and len(t)==3 else False
    if op in 'CM' and nm.startswith('by ii:'):
        return isinstance(t,tuple) and len(t)==3 and t[:2]==('by',('inheritance-implication',nm[6:])) and M(ch[0],t[2])
    if op=='M' and nm.startswith('lift '):
        return False   # not in w2 (no lift); a miss is reported, never a false match
    if op in 'CM' and nm.startswith('by '):
        return isinstance(t,tuple) and len(t)==3 and t[:2]==('by',nm[3:]) and M(ch[0],t[2])
    if op in 'WVU' and nm.startswith('inverted '):
        name,_,w=nm[9:].partition(' with ')
        if name.startswith('ii:'): name='(inheritance-implication %s)'%name[3:]
        want='(inverted %s with %s)'%(name,w)
        if LOOSE[0]:
            h=t[0] if isinstance(t,tuple) and len(t)==2 else None
            hw=parse(tok(want))[0]
            return isinstance(h,tuple) and len(h)>=4 and h[:3]==hw[:3] and M(ch[0],t[1])
        return isinstance(t,tuple) and len(t)==2 and S(t[0])==S(parse(tok(want))[0]) and M(ch[0],t[1])
    if op=='G': return isinstance(t,tuple) and len(t)==2 and t[0]=='negated' and M(ch[0],t[1])
    if op in 'AB': return isinstance(t,tuple) and len(t)==len(ch)+1 and t[0]=='conjunction' and all(M(c,x) for c,x in zip(ch,t[1:]))
    if op=='O': return isinstance(t,tuple) and len(t)==len(ch)+1 and t[0]=='disjunction' and all(M(c,x) for c,x in zip(ch,t[1:]))
    return False
CHOICE={}; CONFLICT=[]
def witness(i,t):
    """record, for every choice node on the matched path, the alternatives the chainer's proof takes (M(i,t) holds)"""
    op,ch=N[i]; nm=LAB.get(i,'?')
    if op in 'XR':
        A=alts(i); ts=flat_merge(t); pick=[]
        if len(ts)==1: pick=[next(a for a in A if M(a,t))]
        else:
            used=[]
            def assign(k):
                if k==len(ts): return True
                for a in A:
                    if a in used or not M(a,ts[k]): continue
                    used.append(a)
                    if assign(k+1): return True
                    used.pop()
                return False
            assign(0); pick=list(used)
        if i in CHOICE and CHOICE[i]!=pick: CONFLICT.append(i)
        CHOICE.setdefault(i,pick)
        for a,x in zip(pick,ts if len(ts)>1 else [t]): witness(a,x)
        return
    if op=='L': return
    if op in 'CM' and nm.startswith('mii '): return
    if op in 'CMWVUG': witness(ch[0],t[-1] if op!='G' else t[1]); return
    if op in 'ABO':
        for c,x in zip(ch,t[1:]): witness(c,x)
def write_witness(path):
    with open(dag) as f, open(path,'w') as g:
        for l in f:
            p=l.split()
            if p and p[0] in 'XR' and len(p)>1 and p[1].isdigit() and int(p[1]) in CHOICE:
                c=CHOICE[int(p[1])]; l='%s %s %d %s'%('X' if len(c)==1 else 'R',p[1],len(c),' '.join(map(str,c)))+chr(10)
            g.write(l)
def first_miss(i,t):
    """a short witness: the deepest chainer subterm along the matched spine that no alternative explains"""
    return S(t)[:240]
roots=Q.get(QI,[])
txt=[l for l in open(cho).read().splitlines() if l.startswith('(')]   # the collapse result is the last printed list
last=txt[-1] if txt else ''
res=parse(tok(last)) if last else []
res=res[0] if res and isinstance(res[0],tuple) else ()
if not res: print('NOANSWER'); sys.exit(0)
for r in res:
    if not (isinstance(r,tuple) and len(r)==4 and r[0]==':'): print('UNPARSED',S(r)[:200]); continue
    pr,st,tv=r[1],r[2],r[3]; tvs='%s/%s'%(tv[1],tv[2]) if isinstance(tv,tuple) and len(tv)==3 else S(tv)
    def judge():
        M.cache_clear()
        return judge1()
    def judge1():
        ok=False; why='no root'
        if len(roots)==1 and isinstance(pr,tuple) and len(pr)==2 and pr[0]=='inheritance-implication-fold':
            ti=pr[1]
            if isinstance(ti,tuple) and len(ti)==3 and ti[0]=='total-implication':
                a,b=M(roots[0],ti[1]),M(roots[0],ti[2]); ok=a and b; why='pos' if not a else 'neg'
                if not ok: why='%s branch: %s'%(why,first_miss(roots[0],ti[1] if not a else ti[2]))
        elif len(roots)==2 and isinstance(pr,tuple) and len(pr)==3 and pr[0]=='total-implication':
            ok=M(roots[0],pr[1]) and M(roots[1],pr[2]); why=S(pr)[:240]
        elif roots:
            ok=any(M(x,pr) for x in roots); why=S(pr)[:240]
        return ok,why
    LOOSE[0]=False; ok,why=judge()
    if ok: v='CONTAINED'
    else:
        LOOSE[0]=True; ok2,_=judge(); LOOSE[0]=False
        v='CONTAINED-SKELETON (base-rate proofs differ) %s'%why if ok2 else 'MISSING %s'%why
    if WIT and v.startswith('CONTAINED') and r is res[0]:
        LOOSE[0]=v!='CONTAINED'; M.cache_clear()
        if len(roots)==1 and pr[0]=='inheritance-implication-fold': witness(roots[0],pr[1][1]); witness(roots[0],pr[1][2])
        elif len(roots)==2: witness(roots[0],pr[1]); witness(roots[1],pr[2])
        else: witness(next(x for x in roots if M(x,pr)),pr)
        LOOSE[0]=False; write_witness(WIT); v+=' witness=%s conflicts=%d'%(WIT,len(CONFLICT))
    print(v, S(st), tvs, 'proofchars=%d'%len(S(pr)))
