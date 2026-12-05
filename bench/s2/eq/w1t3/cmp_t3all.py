import sys,re,subprocess
sys.path.insert(0,'tmp')
from proof_cmp import C
def toks(s): return re.findall(r'"(?:[^"\\]|\\.)*"|\(|\)|[^\s()]+',s)
def parse(ts,i=0):
    if ts[i]!='(': return ts[i],i+1
    o=[];i+=1
    while ts[i]!=')':
        x,i=parse(ts,i); o.append(x)
    return o,i+1
def un(t): return t if isinstance(t,str) else '('+' '.join(un(x) for x in t)+')'
def cv(s):
    ids={}
    def f(m):
        v=m.group(0); ids.setdefault(v,len(ids)); return '$V%d'%ids[v]
    return re.sub(r'\$[A-Za-z0-9_]+',f,' '.join(toks(s)).replace('( ','(').replace(' )',')'))
def W(e):
    o='';i=0
    while True:
        j=e.find(' with ',i)
        if j<0: return o+e[i:]
        o+=e[i:j]+' with WITH*'; d=0; k=j+6
        while k<len(e):
            if e[k]=='(': d+=1
            elif e[k]==')':
                if d==0: break
                d-=1
            k+=1
        i=k
n=sys.argv[1]
E={}
for l in subprocess.run(['python3','tmp/exp_proofs.py','trace6/examples/%s.metta'%n],capture_output=True,text=True).stdout.splitlines():
    st,pr,tv=[x.strip() for x in l[2:].split(' | ')]
    E.setdefault(cv(st),[]).append((un(parse(toks(pr))[0]),un(parse(toks(tv))[0])))
for l in open('tmp/t3/run/%s.out'%n,errors='replace'):
    if not l.startswith('(route '): continue
    r,_=parse(toks(l))
    for a in r[2]:
        prf,st,tv=un(a[1]),un(a[2]),un(a[3]); ex=E.get(cv(st),[])
        if not ex: print(n,r[1],'NOEXP',st[:80]); continue
        tvok=any(tv==t for p,t in ex)
        pk='RAW' if any(prf==p for p,t in ex) else 'MSET' if any(C(prf)==C(p) for p,t in ex) else 'WITH' if any(C(W(prf))==C(W(p)) for p,t in ex) else 'DIFF'
        print(n,r[1],pk,'TV-EQ' if tvok else 'TV-DIFF got=%s exp=%s'%(tv,[t for p,t in ex]),st[:70])
