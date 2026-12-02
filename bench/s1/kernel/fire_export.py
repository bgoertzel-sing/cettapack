# Export every kernel-scope firing from trace v5 as: CODE inputs... NOUT expected...  (MeTTa cpu-out = ground truth)
import sys,re
N=r'([-0-9.eE]+)'; S=re.compile(r'\(STV '+N+' '+N+r'\)')
def parse(t):
    t=t.strip()
    if t in ('no-evidence','(no-evidence)'): return None
    v=[tuple(map(float,x)) for x in S.findall(t)]
    if t.startswith('(CTV'): return (v[0],v[1])
    return v[0] if v else 'NA'
def split(s):
    s=s.strip()[1:-1]; out=[];d=0;cur=''
    for ch in s:
        if ch=='(': d+=1
        if ch==')': d-=1
        if ch==' ' and d==0:
            if cur: out.append(cur); cur=''
            continue
        cur+=ch
    if cur: out.append(cur)
    return out
def flat(x): return [] if x is None else (list(x) if isinstance(x[0],tuple) else [x])
def stv(x): return '%r %r'%x
def has(x): return ('0 0 0' if x is None else '1 '+stv(x))
o=open(sys.argv[1],'w'); n=0
def emit(code,ins,outs):
    global n; o.write('%s %s %d %s\n'%(code,ins,len(outs)*2,' '.join(stv(x) for x in outs))); n+=1
for f in sys.argv[2:]:
    cur=None
    def close():
        if cur and cur[2]==0: emit(cur[0],cur[1],[])
    for l in open(f,errors='replace'):
        if l.startswith('(cpu-fire '):
            close(); cur=None
            m=re.match(r'\(cpu-fire (\S+) (.*)\)$',l.rstrip()); fn=m.group(1); a=[parse(x) for x in split(m.group(2))]
            if fn=='CTVModusPonensFormula':
                p=a[0][0] if isinstance(a[0][0],tuple) else a[0]; ins='M '+stv(p)+' '+stv(a[1][0])+' '+stv(a[1][1])
            elif fn=='AndFormula': ins='A '+stv(a[0])+' '+stv(a[1])
            elif fn=='ImplicationCTVFormula':
                if isinstance(a[2][0],tuple): ins='P '+stv(a[2][0])+' '+stv(a[2][1])
                else: ins='I '+has(a[0])+' '+has(a[1])+' '+stv(a[2])
            elif fn=='CTVInversionFormula': ins='V '+has(a[0])+' '+has(a[1])+' '+stv(a[2][0])+' '+stv(a[2][1])
            elif fn=='MemberInheritanceEvidenceFormula': ins='E '+has(a[0])
            else: continue
            cur=[ins[0],ins[2:],0]
        elif l.startswith('(cpu-out ') and cur:
            cur[2]+=1; r=parse(l.split(' ',2)[2][:-2]); emit(cur[0],cur[1],flat(r))
    close()
print(n,'firings exported')
