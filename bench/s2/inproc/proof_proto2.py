import sys,re
dag,mp=sys.argv[1],sys.argv[2]
N={};Q=[]
for l in open(dag):
    t=l.split()
    if not t or t[0]=='N': continue
    if t[0]=='Q': Q.append((int(t[1]),[int(x) for x in t[3:3+int(t[2])]])); continue
    op,i=t[0],int(t[1])
    if op in 'AROGB': N[i]=(op,[int(x) for x in t[3:3+int(t[2])]])
    elif op=='P': N[i]=(op,[int(t[2]),int(t[3])])
    elif op in 'MCWV': N[i]=(op,[int(t[2])])
    elif op=='L': N[i]=(op,[])
    else: N[i]=(op,None)
T={};QS={}
for l in open(mp):
    l=l.rstrip('\n')
    m=re.match(r'^Q (\d+) (\S+) (.*?) exp ',l)
    if m: QS[int(m.group(1))]=m.group(3); continue
    m=re.match(r'^(\d+) (.*?)(?: = (.*))?$',l)
    if m: T[int(m.group(1))]=(m.group(2),m.group(3))
def hasC(i): op,ch=N[i]; return op=='C' or any(hasC(x) for x in (ch or []))
def P(i,ctx):
    op,ch=N[i]; nm=T.get(i,('?',None))[0]
    if ch is None: return '(?%s %s)'%(op,nm)
    if op=='L': return '(ctx proof %d)'%ctx if nm in('hyp','hyppos','hypneg') else nm
    if op=='C':
        if nm.startswith('mii '): return '(by (inheritance-implication %s) (ctx proof %d))'%(nm[4:],ctx)
        if nm.startswith('by ii:'): return '(by (inheritance-implication %s) %s)'%(nm[6:],P(ch[0],ctx))
        if nm.startswith('by '): return '(%s %s)'%(nm,P(ch[0],ctx))
        return '(?C %s)'%nm
    c=[P(x,ctx) for x in ch]
    if op=='G': return '(negated %s)'%c[0]
    if op=='W' and nm.startswith('inverted ii:'): return '((inverted (inheritance-implication %s) with WITH*) %s)'%(nm[12:],c[0])
    if op=='W' and nm.startswith('inverted '): return '((inverted %s with WITH*) %s)'%(nm[9:],c[0])
    if op=='B': return '(conjunction %s)'%' '.join(c)
    if op=='V' and nm.startswith('inverted '): return '((inverted %s with WITH*) %s)'%(nm[9:],c[0])
    if op=='P' and nm.startswith('eres'): return '(conjunction %s %s)'%(c[0],c[1])
    if op=='P' and nm.startswith('proj '): return '((proj %s %s) %s)'%(nm[5:],c[0],c[1])
    if op=='A': return '(conjunction %s)'%' '.join(c)
    if op=='O': return '(disjunction %s)'%' '.join(c)
    if op=='R': return '(merge/revision %s)'%' '.join(c)
    if op=='M' and nm.startswith('lift ') and N[ch[0]][0]=='A':
        cc=[P(x,ctx) for x in N[ch[0]][1]]
        pre=cc[0] if len(cc)==2 else '(conjunction %s)'%' '.join(cc[:-1])
        return '((inheritance-rule-lift %s) %s %s)'%(nm[5:],pre,cc[-1])
    if op=='M': return '(%s %s)'%(nm,c[0])
    return '(?%s)'%op
k=0
for qi,roots in Q:
    if len(roots)==2: pr='(total-implication %s %s)'%(P(roots[0],k),P(roots[1],k+1)); k+=2
    elif hasC(roots[0]): pr='(inheritance-implication-fold (total-implication %s %s))'%(P(roots[0],k),P(roots[0],k+1)); k+=2
    else: pr=P(roots[0],k)
    ns=T.get(roots[0],(None,None))[1]
    st=ns if (ns and 'HYP*' not in ns) else QS.get(qi)
    print('Q',qi,st,pr)
