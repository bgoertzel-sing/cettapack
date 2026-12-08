"""p4b item 5 prototype (not on any path): hash-cons an exported DAG. Nodes with the same op, constants, map label and
(canonical) children become one node; Q roots are renamed. Writes DAG2 MAP2. Used to estimate what structural sharing in
the exporter would save (the p4b memo rebuilds a key's node per cut context, and many rebuilds are identical).
usage: p4b_hashcons.py DAG MAP DAG2 MAP2"""
import re,sys
dag,mp,dag2,mp2=sys.argv[1:5]
lab={}; qmap=[]
for l in open(mp):
    l=l.rstrip('\n')
    if l.startswith('Q '): qmap.append(l); continue
    m=re.match(r'^(\d+) (.*)$',l)
    if m: lab[int(m.group(1))]=m.group(2)
canon={}; table={}; out=[]; newlab=[]; qs=[]
for l in open(dag):
    t=l.split()
    if not t or t[0]=='N': continue
    if t[0]=='Q': qs.append(t); continue
    op,i=t[0],int(t[1])
    if op=='L': kp=[]
    elif op in 'MCVW': kp=[2]
    elif op=='U': kp=[2,3,4]
    elif op=='P': kp=[2,3]
    else: kp=list(range(3,3+int(t[2])))
    tt=list(t)
    for p in kp: tt[p]=str(canon[int(t[p])])
    full=lab.get(i,'')
    key=(op,tuple(tt[2:]),full.split(' = ')[0])
    if key not in table:
        n=len(out); table[key]=n; tt[1]=str(n); out.append(' '.join(tt)); newlab.append('%d %s'%(n,full.split(' ',0)[0] if False else full))
    canon[i]=table[key]
with open(dag2,'w') as g:
    g.write('N %d\n'%len(out)); g.write('\n'.join(out)+'\n')
    for t in qs: g.write('Q %s %s %s\n'%(t[1],t[2],' '.join(str(canon[int(x)]) for x in t[3:3+int(t[2])])))
with open(mp2,'w') as g: g.write('\n'.join(newlab+qmap)+'\n')
print('nodes', len(canon), '->', len(out))
