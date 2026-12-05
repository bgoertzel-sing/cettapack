import sys,re
def term_end(s,i):
    if s[i]=='(':
        d=0
        for k in range(i,len(s)):
            if s[k]=='(': d+=1
            elif s[k]==')':
                d-=1
                if d==0: return k+1
        return len(s)
    k=i
    while k<len(s) and s[k] not in ' ()': k+=1
    return k
def cv(s):
    ids={}
    def f(m):
        v=m.group(0); ids.setdefault(v,len(ids)); return '$V%d'%ids[v]
    return re.sub(r'\$[A-Za-z0-9_]+',f,s)
K='tmp/t3/pair'; n=sys.argv[1]; P=[]; seen=set(); nq=0
for l in open('%s/%s.proto2.out'%(K,n)):
    l=l.rstrip('\n')
    if not l.startswith('Q '): continue
    nq+=1; r=l.split(' ',2)[2]; e=term_end(r,0); b=r[:e]; p=r[e:].strip()
    if (b,p) in seen: continue
    seen.add((b,p)); P.append((b,p))
open('%s/%s.proofs'%(K,n),'w').write(''.join('%s\t%s\n'%x for x in P))
open('%s/%s.proofs.metta'%(K,n),'w').write(''.join('(pln-proof "%s" %s %s)\n'%(cv(b),b,p) for b,p in P))
print(n,'Qlines',nq,'unique',len(P),'keys',len(set(cv(b) for b,p in P)))
