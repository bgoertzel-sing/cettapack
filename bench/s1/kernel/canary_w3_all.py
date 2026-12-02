import sys,re; sys.path.insert(0,'kernel'); from pln_ref import *
src=open('wt/build/s0/image-base/examples/s0_w3_benchgen.metta').read()
fact={}; rule={}
for m in re.finditer(r'\(: \(bench-base-fact s0Bench (\d+) (\d+)\) \(BenchFact s0Bench \d+ \d+\) \(STV ([0-9.]+) ([0-9.]+)\)\)',src):
    fact[('F',int(m.group(1)),int(m.group(2)))]=(float(m.group(3)),float(m.group(4)))
P=r'\(BenchFact s0Bench (\d+) (\d+)\)|\(BenchNode s0Bench (\d+) (\d+) (\d+)\)'
def key(t):
    g=re.match(P,t).groups(); return ('F',int(g[0]),int(g[1])) if g[0] else ('N',int(g[2]),int(g[3]),int(g[4]))
for m in re.finditer(r'\(: \(bench-main-rule s0Bench (\d+) (\d+) (\d+)\) \(Implication \(And ((?:\([^()]*\) ?)+)\) (\([^()]*\))\) \(CTV \(STV ([0-9.]+) ([0-9.]+)\) \(STV ([0-9.]+) ([0-9.]+)\)\)\)',src):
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
ref=[re.findall(r'\(STV ([-0-9.eE]+) ([-0-9.eE]+)\)',l)[-1] for l in open('out/ref/w3-benchgen/s0_w3_benchgen.r1.stdout').read().splitlines()[-3:]]
print('facts',len(fact),'rules',len(rule))
for i,(rs,rc) in enumerate(ref,1):
    t=tv(('T',i)); print(i,repr(t[0]),repr(t[1]),'ref',rs,rc,'EXACT' if (repr(t[0])==rs or float(rs)==t[0]) and float(rc)==t[1] else 'diff=%g'%abs(float(rc)-t[1]))
