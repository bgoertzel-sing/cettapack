import sys,re
f=sys.argv[1]; N=r'([-0-9.eE]+)'; S=re.compile(r'\(STV '+N+' '+N+r'\)')
prod={}; cur=None; i=0
for l in open(f,errors='replace'):
    i+=1
    if l.startswith('(cpu-fire '):
        m=re.match(r'\(cpu-fire (\S+) (.*)\)$',l.rstrip()); cur=(m.group(1).replace('Formula',''),[tuple(map(float,x)) for x in S.findall(m.group(2))],i)
    elif l.startswith('(cpu-out ') and cur:
        for t in S.findall(l): prod.setdefault(tuple(map(float,t)),cur)
    elif l.startswith('(fold-fire '):
        t=S.findall(l); k=re.match(r'\(fold-fire \(?([A-Za-z-]+)',l).group(1)
        if t: prod.setdefault(tuple(map(float,t[-1])),('fold:'+k,[],i))
ans=[tuple(map(float,S.findall(l)[-1])) for l in open(f,errors='replace') if l.startswith('((:')]
def show(tv,d,seen):
    p=prod.get(tv)
    if p is None: print('  '*d+'LEAF %.6g %.6g'%tv); return
    print('  '*d+'%s L%d -> %.6g %.6g'%(p[0],p[2],tv[0],tv[1]))
    if d>12 or tv in seen: return
    for x in p[1]:
        if x!=tv: show(x,d+1,seen|{tv})
show(ans[int(sys.argv[2])],0,frozenset())
