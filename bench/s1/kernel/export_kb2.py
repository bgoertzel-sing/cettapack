# Generic export of a compileadd KB: every flat-atom STV fact and every Implication rule with a CTV.
# Output lines: F id s c | R concl n p1..pn s_pos c_pos s_neg c_neg | Q id ; atom names -> argv[2]
import sys,re
src=open(sys.argv[1]).read(); ids={}; names=[]
def nid(k):
    if k not in ids: ids[k]=len(ids); names.append(k)
    return ids[k]
A=r'\([A-Za-z][^()]*\)'; NUM=r'([-0-9.eE]+)'
out=[]; seen=set()
def emit(l):
    if l not in seen: seen.add(l); out.append(l)
for m in re.finditer(r'!\(compileadd \w+ \(: \([^()]*\) ('+A+r') \(STV '+NUM+' '+NUM+r'\)\)\)',src):
    emit('F %d %s %s'%(nid(m.group(1)),m.group(2),m.group(3)))
for m in re.finditer(r'!\(compileadd \w+ \(: \([^()]*\) \(Implication (\(And (?:'+A+r' ?)+\)|'+A+r') ('+A+r')\) \(CTV \(STV '+NUM+' '+NUM+r'\) \(STV '+NUM+' '+NUM+r'\)\)\)\)',src):
    p=m.group(1)
    prem=[nid(x) for x in re.findall(A,p[5:-1])] if p.startswith('(And ') else [nid(p)]
    emit('R %d %d %s %s %s %s %s'%(nid(m.group(2)),len(prem),' '.join(map(str,prem)),*m.group(3,4,5,6)))
for q in re.findall(r'\(: \$prf ('+A+r') \$tv\)',src): out.append('Q %d'%nid(q))
print('\n'.join(out))
open(sys.argv[2],'w').write('\n'.join('%d\t%s'%(i,n) for i,n in enumerate(names))+'\n')
