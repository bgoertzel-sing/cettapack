import re
exec(open('out/k3/fr_search2.py').read().split("V=set(); O=[]")[0])
F='out/s1tr5/w1-examples/flyingraven.r1.stdout'
n=0
for i,l in enumerate(open(F,errors='replace'),1):
    if not l.startswith('(cpu-fire CTVModusPonensFormula'): continue
    xs=[(float(s),float(c)) for s,c in re.findall(r'STV ([0-9.e-]+) ([0-9.e-]+)',l)]
    if len(xs)!=3: continue
    o=MP(*xs)
    if abs(o[0]-0.9800985514777617)<1e-12 or abs(o[0]-0.98999624927)<1e-9 or abs((1-o[0])-0.0100037507)<1e-9:
        print(i,'out',o,'in',xs); n+=1
print('matches',n)
