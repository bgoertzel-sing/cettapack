import sys,re
E='/hive/protomega/work/pln-s2/tmp/img-s2/examples'; K='/hive/protomega/work/pln-s2/tmp/t3'
def tops(s):
    out=[];i=0;n=len(s)
    while i<n:
        if s[i]==';':
            j=s.find('\n',i); j=n if j<0 else j; i=j; continue
        if s[i]=='!' or s[i]=='(':
            st=i; k=i+1 if s[i]=='!' else i; d=0
            while k<n:
                c=s[k]
                if c=='"':
                    k+=1
                    while k<n and s[k]!='"': k+= 2 if s[k]=='\\' else 1
                elif c=='(': d+=1
                elif c==')':
                    d-=1
                    if d==0: break
                k+=1
            out.append(s[st:k+1]); i=k+1; continue
        i+=1
    return out
def sub(s,i):
    d=0;k=i
    while k<len(s):
        if s[k]=='(': d+=1
        elif s[k]==')':
            d-=1
            if d==0: return s[i:k+1]
        k+=1
def queries(f):
    qs=[]
    for m in re.finditer(r'\(query\s+(\d+)\s+(\S+)\s+\(:\s+(\$\S+)\s+',f):
        st=m.end(); depth=0; k=st
        while True:
            c=f[k]
            if c=='(': depth+=1
            elif c==')':
                if depth==0: break
                depth-=1
            elif c.isspace() and depth==0: break
            k+=1
        qs.append((m.group(1),m.group(2),f[st:k]))
    return qs
n=sys.argv[1]; s=open('%s/%s.metta'%(E,n)).read()
DEN=set(l.split(' ',1)[1].strip() for l in open(K+'/search_dep.txt') if l.startswith(n+' '))
PF=[l for l in open('%s/%s.proofs.metta'%(K,n)).read().strip().split('\n') if not any(l.startswith('(pln-proof "%s"'%d) for d in DEN)]
print(n,'denied',len(DEN))
pre=['\n'.join(PF),open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'../../inproc/pln_wrap2.metta')).read().strip(),'!(callPredicate (Predicate (cettapack_pln_load "%s/%s.dag" "%s/%s.map")))'%(K,n,K,n)]
MK=set(l.split()[2] for l in open('%s/%s.map'%(K,n)) if l.startswith('Q ') and len(l.split())>2)
QI={int(l.split()[1]):l.split()[2] for l in open('%s/%s.map'%(K,n)) if l.startswith('Q ') and len(l.split())>2}
if any('@q' in v for v in QI.values()):
    PA=[l for l in open('%s/%s.proofs.metta'%(K,n)).read().strip().split('\n')]
    assert len(PA)==len(QI), ('proof lines vs Q lines',len(PA),len(QI))
    PK=['(pln-proof-k %s '%QI[i]+l[len('(pln-proof '):] for i,l in enumerate(PA) if l.startswith('(pln-proof ') and not any(l.startswith('(pln-proof "%s"'%d) for d in DEN)]
    pre[0]='\n'.join(PK)
    print(n,'snapshot-scoped proofs',len(PK))
print(n,'map_qkeys',sorted(k for k in MK if '@q' in k))
o=[];loaded=False;nq=0;nafter=0
for f in tops(s):
    if f.startswith('!') and '(query ' in f:
        if not loaded: o+=pre; loaded=True
        for N,kb,st in queries(f):
            nk='%s@q%d'%(kb,nq)
            if nk in MK: o.append('!(pln-query-k %s %s %s %s)'%(N,nk,kb,st))
            else: o.append('!(pln-query %s %s %s)'%(N,kb,st))
            nq+=1
    else:
        o.append(f)
        if loaded: nafter+=1
if not loaded: o+=pre
open('%s/s2t4_%s.metta'%(E,n),'w').write('\n'.join(o)+'\n')
print(n,'queries',nq,'forms_after_first_query',nafter)
