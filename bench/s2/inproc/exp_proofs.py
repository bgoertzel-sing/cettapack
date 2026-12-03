import sys
sys.path.insert(0,'tmp')
from proof_cmp import tok,parse,show
s=open(sys.argv[1]).read()
s='\n'.join(l.split(';')[0] if not l.lstrip().startswith(';') else '' for l in s.split('\n'))
ts=tok('('+s+')'); top=parse(ts)
out=[]
def walk(x):
    if isinstance(x,list):
        if len(x)==4 and x[0]==':' and not (isinstance(x[1],str) and x[1].startswith('$')):
            out.append((show(x[2]),show(x[1]),show(x[3])))
        for y in x: walk(y)
walk(top)
for st,pr,tv in out: print('E',st,'|',pr,'|',tv)
