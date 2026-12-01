import sys,re; sys.path.insert(0,'kernel'); from pln_ref import *
src=open('w4.metta').read()
fact={}; rule={}
for m in re.finditer(r'\(: \(bench-base-fact s1Bench (\d+) (\d+)\) \(BenchFact s1Bench \d+ \d+\) \(STV ([0-9.]+) ([0-9.]+)\)\)',src):
    fact[('F',int(m.group(1)),int(m.group(2)))]=(float(m.group(3)),float(m.group(4)))
P=r'\(BenchFact s1Bench (\d+) (\d+)\)|\(BenchNode s1Bench (\d+) (\d+) (\d+)\)'
def key(t):
    g=re.match(P,t).groups(); return ('F',int(g[0]),int(g[1])) if g[0] else ('N',int(g[2]),int(g[3]),int(g[4]))
for m in re.finditer(r'\(: \(bench-main-rule s1Bench (\d+) (\d+) (\d+)\) \(Implication \(And ((?:\([^()]*\) ?)+)\) (\([^()]*\))\) \(CTV \(STV ([0-9.]+) ([0-9.]+)\) \(STV ([0-9.]+) ([0-9.]+)\)\)\)',src):
    prem=[key(x) for x in re.findall(r'\([^()]*\)',m.group(4))]
    concl=m.group(5); c=('T',int(m.group(1))) if 'BenchTarget' in concl else key(concl)
    rule[c]=(prem,((float(m.group(6)),float(m.group(7))),(float(m.group(8)),float(m.group(9)))))
memo={}
def tv(k):
    if k in fact: return fact[k]
    if k in memo: return memo[k]
    prem,ctv=rule[k]; a=tv(prem[0])
    for p in prem[1:]: a=And(a,tv(p))
    memo[k]=MP(a,ctv); return memo[k]
print('facts',len(fact),'rules',len(rule))
for i in range(1,11):
    t=tv(('T',i)); print('T%d %r %r'%(i,t[0],t[1]))
