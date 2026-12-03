import re
P='/hive/protomega/work/pln-s2/tmp/t4/'
def routes(f):
    out=[]
    for l in open(f,errors='replace'):
        if l.startswith('(route'):
            k=l.split()[1]
            tv=sorted(tuple(map(float,m)) for m in re.findall(r'[SC]TV ([0-9.eE+-]+) ([0-9.eE+-]+)\)',l))
            out.append((k,tv))
    return out
a=routes(P+'f4run/existential_residual.out'); b=routes(P+'existential_residual.kern4.out')
print(len(a),len(b))
for i,(x,y) in enumerate(zip(a,b)):
    print(i,x[0],y[0],'EQ' if x[1]==y[1] else 'DIFF',len(x[1]),len(y[1]))
    if x[1]!=y[1]: print('  nat',x[1][:6]); print('  chn',y[1][:6])
