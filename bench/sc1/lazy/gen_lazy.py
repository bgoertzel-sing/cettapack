#!/usr/bin/env python3
"""sc-p1 Do 3: lazy KB ingest wrapper.
usage: gen_lazy.py EXAMPLE DAG MAP PROTO2_OUT OUT_PREFIX
writes OUT_PREFIX.eager.metta (S2 ordfix in-place wrapper: every compileadd runs where it stands)
and    OUT_PREFIX.lazy.metta  (compileadds deferred into sidecar groups OUT_PREFIX.g<i>.metta, one group
       per run of compileadds between two queries; a query first asks the kernel and, only if the kernel
       has no answer, imports the groups that precede it and are not yet imported, then runs the chainer).
Native answers come from the per-query snapshot map (<kb>@q<N>), so the kernel never depends on chainer
ingest; the chainer sees exactly the compileadds that precede the query, as in the plain program."""
import sys, os, re
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE,'..','..','s2','eq','timing'))
ex,dag,mp,p2o,outp=sys.argv[1:6]
src=open(ex).read()
# top-level form splitter and query extractor, same as S2 gen_t3b_wrap.py / ordfix gen_t3_wrap_ord.py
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
# proofs (p2m_t3b.py logic, no deny list)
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
PA=[]
for l in open(p2o):
    l=l.rstrip('\n')
    if not l.startswith('Q '): continue
    r=l.split(' ',2)[2]; e=term_end(r,0); PA.append((r[:e],r[e:].strip()))
QI={int(l.split()[1]):l.split()[2] for l in open(mp) if l.startswith('Q ') and len(l.split())>2}
MK=set(QI.values())
snap=any('@q' in v for v in QI.values())
if snap:
    PF=['(pln-proof-k %s "%s" %s %s)'%(QI[i],cv(b),b,p) for i,(b,p) in enumerate(PA)]
else:
    seen=set(); PF=[]
    for b,p in PA:
        if (b,p) in seen: continue
        seen.add((b,p)); PF.append('(pln-proof "%s" %s %s)'%(cv(b),b,p))
W=open(os.path.join(HERE,'..','..','s2','inproc','pln_wrap2.metta')).read().strip()
LZ=open(os.path.join(HERE,'pln_lazy.metta')).read().strip()
pre=['\n'.join(PF),W,LZ,'!(callPredicate (Predicate (cettapack_pln_load "%s" "%s")))'%(os.path.abspath(dag),os.path.abspath(mp))]
def is_cadd(f): return f.startswith('!(compileadd ')
eager=[];lazy=[];loaded=False;nq=0;g=0;cur=[];groups=[]
def flush():
    global cur
    if cur:
        # v3 fix: a nested import! of top-level !(compileadd ...) directives leaves the chainer KB empty
        # (forced fallback returned ()), while compileadd called from a function body works. So each deferred
        # compileadd becomes a definition (= (pln-deferred G J) (compileadd ...)), run in order on ingest.
        G=len(groups); p=os.path.abspath('%s.g%d.metta'%(outp,G))
        open(p,'w').write(''.join('(= (pln-deferred %d %d) %s)\n'%(G,j,c[1:]) for j,c in enumerate(cur)))
        groups.append((p,len(cur))); cur=[]
for f in tops(src):
    if f.startswith('!') and '(query ' in f:
        if not loaded: eager.extend(pre); lazy.extend(pre); loaded=True
        flush()
        for N,kb,st in queries(f):
            nk='%s@q%d'%(kb,nq)
            if nk in MK: eager.append('!(pln-query-k %s %s %s %s)'%(N,nk,kb,st))
            else: eager.append('!(pln-query %s %s %s)'%(N,kb,st))
            ps=' '.join('("%s" %d)'%(p,n) for p,n in groups)
            if nk in MK: lazy.append('!(pln-query-lazy-k %s %s %s %s (%s))'%(N,nk,kb,st,ps))
            else: lazy.append('!(pln-query-lazy %s %s %s (%s))'%(N,kb,st,ps))
            nq+=1
    else:
        eager.append(f)
        if is_cadd(f): cur.append(f)
        else: lazy.append(f)
flush()
open(outp+'.eager.metta','w').write('\n'.join(eager)+'\n')
open(outp+'.lazy.metta','w').write('\n'.join(lazy)+'\n')
# forced-fallback variants (fixture for the chainer path): no kernel load, so every native lookup is empty
LD=pre[-1]
open(outp+'.eagerfb.metta','w').write('\n'.join(x for x in eager if x!=LD)+'\n')
open(outp+'.lazyfb.metta','w').write('\n'.join(x for x in lazy if x!=LD)+'\n')
print('queries',nq,'groups',len(groups),'deferred',sum(1 for f in tops(src) if is_cadd(f)),'snapshot',snap)
