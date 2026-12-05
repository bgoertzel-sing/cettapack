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
_d=__import__('os').path.dirname(__import__('os').path.abspath(__file__))
CO=set(l.strip() for l in open(_d+'/../../inproc/chainer_only.txt') if l.strip() and not l.startswith('#'))
if n in CO:
    open('%s/s2t3_%s.metta'%(E,n),'w').write(s); print(n,'chainer_only: all queries to chainer'); sys.exit(0)
keep=[];qforms=[]
for f in tops(s):
    if f.startswith('!') and '(query ' in f: qforms+=queries(f)
    else: keep.append(f)
o=keep[:]
DEN=set(l.split(' ',1)[1].strip() for l in open(K+'/search_dep.txt') if l.startswith(n+' '))
PF=[l for l in open('%s/%s.proofs.metta'%(K,n)).read().strip().split('\n') if not any(l.startswith('(pln-proof "%s"'%d) for d in DEN)]
print(n,'denied',len(DEN))
o.append('\n'.join(PF))
o.append(open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'../../inproc/pln_wrap2.metta')).read().strip())
o.append('!(callPredicate (Predicate (cettapack_pln_load "%s/%s.dag" "%s/%s.map")))'%(K,n,K,n))
for N,kb,st in qforms: o.append('!(pln-query %s %s %s)'%(N,kb,st))
open('%s/s2t3_%s.metta'%(E,n),'w').write('\n'.join(o)+'\n')
print(n,'kept',len(keep),'queries',len(qforms))
