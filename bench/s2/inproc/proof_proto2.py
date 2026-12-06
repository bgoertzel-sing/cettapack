import sys,re,os
dag,mp=sys.argv[1],sys.argv[2]
# p2c (t-2026-12-06-cettapack-sc-p2c-live): proof forms for P5 (J marginal-proj, same-source pools), P7 (FoldAll
# element proofs), X (overlap: the max-confidence child), and one proof per root for a multi-answer (open) query.
# CETTAPACK_P2C=0 restores main 1217669's output byte for byte.
P2C=os.environ.get('CETTAPACK_P2C','1')!='0'
N={};Q=[];D={}
for l in open(dag):
    t=l.split()
    if not t or t[0]=='N': continue
    if t[0]=='Q': Q.append((int(t[1]),[int(x) for x in t[3:3+int(t[2])]])); continue
    op,i=t[0],int(t[1])
    if op=='L': D[i]=(op,[],[float(t[2]),float(t[3])])
    elif op in 'CWV': D[i]=(op,[int(t[2])],[float(x) for x in t[3:]])
    elif op=='M': D[i]=(op,[int(t[2])],[float(x) for x in t[3:7]])
    elif op=='P': D[i]=(op,[int(t[2]),int(t[3])],[])
    elif op in 'AROGBXF' or (P2C and op=='J'): D[i]=(op,[int(x) for x in t[3:3+int(t[2])]],[])
    elif op=='U': D[i]=(op,[int(t[2]),int(t[3]),int(t[4])],[float(x) for x in t[5:9]])
    if op in 'AROGB': N[i]=(op,[int(x) for x in t[3:3+int(t[2])]])
    elif op=='P': N[i]=(op,[int(t[2]),int(t[3])])
    elif op in 'MCWVU': N[i]=(op,[int(t[2])])
    elif op=='L': N[i]=(op,[])
    elif P2C and op in 'JX': N[i]=(op,[int(x) for x in t[3:3+int(t[2])]])
    else: N[i]=(op,None)
T={};QS={}
for l in open(mp):
    l=l.rstrip('\n')
    m=re.match(r'^Q (\d+) (\S+) (.*?) exp ',l)
    if m: QS[int(m.group(1))]=m.group(3); continue
    m=re.match(r'^(\d+) (.*?)(?: = (.*))?$',l)
    if m: T[int(m.group(1))]=(m.group(2),m.group(3))
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import tv_order
HYP={i for i,(lab,_) in T.items() if lab=='hyp'}
TIE=[False]; EV={False:tv_order.Eval(D,HYP,False),True:tv_order.Eval(D,HYP,True)}; NEG=[False]; BAD=[None]
def hasC(i): op,ch=N[i]; return op=='C' or any(hasC(x) for x in (ch or []))
def pool(i):
    # p2c: 'pool K j1 .. jK SRC' (export_kb3 P2C) -> the K (marginal-proj j SRC) terms, in query order; None otherwise
    if not P2C or N[i][0]!='X': return None
    nm=T.get(i,('?',None))[0]
    if not nm.startswith('pool '): return None
    t=nm.split(' '); k=int(t[1]); src=' '.join(t[2+k:])
    return ['(marginal-proj %s %s)'%(j,src) for j in t[2:2+k]]
def P(i,ctx):
    op,ch=N[i]; nm=T.get(i,('?',None))[0]
    if ch is None:
        if P2C: BAD[0]='op %s (%s) has no proof form'%(op,nm)
        return '(?%s %s)'%(op,nm)
    if P2C and op=='L' and nm.startswith('cpu fold'):
        # FoldAll premise: (foldall-proof E1 .. En); the chainer meets the elements in the reverse of the exporter's
        # (KB) order (test.metta dogsInHouseRule); an element of an And pattern is the conjunction of its conjuncts' proofs
        if nm=='cpu fold?': BAD[0]='fold element without a node'; return '(?cpu-fold)'
        gs=nm.split(' ')[2:]
        if not gs: return 'cpu'
        es=[]
        for g in reversed(gs):
            xs=[P(int(x),ctx) for x in g.split(',')]
            es.append(xs[0] if len(xs)==1 else '(conjunction %s)'%' '.join(xs))
        return '(foldall-proof %s)'%' '.join(es)
    if P2C and op=='J': return '(%s)'%nm
    if P2C and op=='X':
        pl=pool(i)
        if pl is not None: return '(conjunction %s)'%' '.join(pl)
        # an overlap node (X, max confidence over sources that share evidence) stays unrendered, as before p2c: the kernel's
        # choice does not follow the chainer's goal-level merge in general (on the suite, every query that would print
        # through an X is TV-diff or kept on the chainer, e.g. best_first_runtime, lifting_merge), so no native proof
        BAD[0]='overlap node (X) has no proof form'; return '(?X %s)'%nm
    if op=='L': return '(ctx proof %d)'%ctx if nm in('hyp','hyppos','hypneg') else nm
    if op=='C':
        if nm.startswith('mii '): return '(by (inheritance-implication %s) (ctx proof %d))'%(nm[4:],ctx)
        if nm.startswith('by ii:'): return '(by (inheritance-implication %s) %s)'%(nm[6:],P(ch[0],ctx))
        if nm.startswith('by '): return '(%s %s)'%(nm,P(ch[0],ctx))
        if P2C: BAD[0]='C label %s has no proof form'%nm
        return '(?C %s)'%nm
    c=[P(x,ctx) for x in ch]
    if op=='G': return '(negated %s)'%c[0]
    if op in 'WVU' and nm.startswith('inverted '):
        # v3.2: the exporter's label carries the base-rate proofs ('inverted NAME with PA PB'); older maps have none
        name,_,w=nm[9:].partition(' with ')
        if name.startswith('ii:'): name='(inheritance-implication %s)'%name[3:]
        return '((inverted %s with %s) %s)'%(name,w or 'WITH*',c[0])
    if op=='B': return '(conjunction %s)'%' '.join(c)
    if op=='P' and nm.startswith('eres'): return '(conjunction %s %s)'%(c[0],c[1])
    if op=='P' and nm.startswith('proj '): return '((proj %s %s) %s)'%(nm[5:],c[0],c[1])
    if op=='A' and P2C:
        cc=[]
        for x,cx in zip(ch,c):
            pl=pool(x); cc.extend(pl if pl is not None else [cx])
        return '(conjunction %s)'%' '.join(cc)
    if op=='A': return '(conjunction %s)'%' '.join(c)
    if op=='O': return '(disjunction %s)'%' '.join(c)
    if op=='R' and len(ch)==2:
        # v3.2 (cos answer 3 Q2): RevisionMergeProof prints the more confident proof first (ties: arrival order,
        # here the kernel's child order; two point TVs (c>=1) keep the order too). TVs in this rendering context.
        ta,tb=EV[NEG[0]](ch[0]),EV[NEG[0]](ch[1])
        if ta[1]<tb[1] and not (ta[1]>=1.0 and tb[1]>=1.0): c=[c[1],c[0]]
        # equal confidences: the chainer keeps arrival order, which depends on its search (deductionrevision ctx 2
        # vs 3). Not predictable here, so the query gets no native proof and falls back to the chainer.
        if ta[1]==tb[1] and not (ta[1]>=1.0 and tb[1]>=1.0): TIE[0]=True
        return '(merge/revision %s)'%' '.join(c)
    if op=='R': return '(merge/revision %s)'%' '.join(c)
    if op=='M' and nm.startswith('lift ') and N[ch[0]][0]=='A':
        cc=[P(x,ctx) for x in N[ch[0]][1]]
        pre=cc[0] if len(cc)==2 else '(conjunction %s)'%' '.join(cc[:-1])
        return '((inheritance-rule-lift %s) %s %s)'%(nm[5:],pre,cc[-1])
    if op=='M': return '(%s %s)'%(nm,c[0])
    if P2C: BAD[0]='op %s has no proof form'%op
    return '(?%s)'%op
def isimpl(s): return bool(s) and s.startswith('(Implication ')
# p2c: the (inheritance-implication-fold ..) form is the chainer's for an Inheritance statement (the shape query); a C
# node under another statement (experimental_toothbrush_member#27, (Member X removed)) prints as the plain proof
def isinh(s): return bool(s) and s.startswith('(Inheritance ')
k=0
for qi,roots in Q:
    TIE[0]=False; BAD[0]=None
    if P2C and roots and not (len(roots)==2 and isimpl(QS.get(qi))) and not (hasC(roots[0]) and isinh(QS.get(qi))):
        # p2c: one proof per root (an open query has one root per answer; before p2c two roots always printed as a
        # total-implication pair, and roots after the first were dropped)
        for r0 in roots:
            TIE[0]=False; BAD[0]=None; pr=P(r0,k)
            ns=T.get(r0,(None,None))[1]
            st=ns if (ns and 'HYP*' not in ns) else QS.get(qi)
            if TIE[0]: sys.stderr.write('TIE %d %s: merge/revision operands with equal confidence, order is search-dependent; no native proof\n'%(qi,st)); continue
            if BAD[0]: sys.stderr.write('NOPROOF %d %s: %s; no native proof\n'%(qi,st,BAD[0])); continue
            print('Q',qi,st,pr)
        continue
    # no proof roots: the kernel gave no answer (P2A: refused or empty) or an edit (sc-fe: rule_rm/fact_rm) removed the
    # only support; no native proof, the query falls back to the chainer
    if not roots: sys.stderr.write('NOANS %d: no kernel answer (refused or empty); no native proof\n'%qi); continue
    if len(roots)==2: pr='(total-implication %s %s)'%(P(roots[0],k),P(roots[1],k+1)); k+=2
    elif hasC(roots[0]):
        a=P(roots[0],k); NEG[0]=True; b=P(roots[0],k+1); NEG[0]=False
        pr='(inheritance-implication-fold (total-implication %s %s))'%(a,b); k+=2
    else: pr=P(roots[0],k)
    ns=T.get(roots[0],(None,None))[1]
    st=ns if (ns and 'HYP*' not in ns) else QS.get(qi)
    if TIE[0]: sys.stderr.write('TIE %d %s: merge/revision operands with equal confidence, order is search-dependent; no native proof\n'%(qi,st)); continue
    if P2C and BAD[0]: sys.stderr.write('NOPROOF %d %s: %s; no native proof\n'%(qi,st,BAD[0])); continue
    print('Q',qi,st,pr)
