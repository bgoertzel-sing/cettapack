# Per-firing equivalence: MeTTa ground truth (cpu-fire ARGS -> cpu-out RESULT, trace v5) vs pln_ref.
import sys,re,glob,collections; sys.path.insert(0,'kernel'); from pln_ref import *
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
FN={'CTVModusPonensFormula':lambda a:MPany(a[0],a[1]),'ImplicationCTVFormula':lambda a:ImplCTV(*a),
    'CTVInversionFormula':lambda a:Inversion(*a),'AndFormula':lambda a:And(*a),
    'MemberInheritanceEvidenceFormula':lambda a:a[0]}
def flat(x): return [] if x is None else (list(x) if isinstance(x[0],tuple) else [x])
st=collections.defaultdict(collections.Counter); maxd=collections.defaultdict(float)
for f in sys.argv[1:]:
    cur=None
    for l in open(f,errors='replace'):
        if l.startswith('(cpu-fire '):
            if cur and cur[2]==0: st[cur[0]]['empty_metta']+=1; cur[3] is None and st[cur[0]].update(['empty_both'])
            m=re.match(r'\(cpu-fire (\S+) (.*)\)$',l.rstrip()); fn=m.group(1)
            if fn not in FN: cur=None; st[fn]['not_in_ref']+=1; continue
            args=[parse(x) for x in split(m.group(2))]
            try: mine=FN[fn](args)
            except Exception as e: mine='ERR'
            cur=[fn,args,0,mine]
        elif l.startswith('(cpu-out ') and cur:
            fn=cur[0]; cur[2]+=1
            r=parse(l[len('(cpu-out ')+len(fn)+1:-2])
            a,b=flat(r),flat(cur[3]) if cur[3] not in ('ERR',) else []
            if len(a)!=len(b): st[fn]['shape_diff']+=1; continue
            d=max([abs(x[0]-y[0])+abs(x[1]-y[1]) for x,y in zip(a,b)] or [0.0])
            maxd[fn]=max(maxd[fn],d); st[fn]['bitexact' if d==0 else 'diff']+=1
    # end-of-file flush
    if cur and cur[2]==0: st[cur[0]]['empty_metta']+=1; cur[3] is None and st[cur[0]].update(['empty_both'])
for fn in sorted(st): print(fn,dict(st[fn]),'max_abs_diff=%g'%maxd[fn])
