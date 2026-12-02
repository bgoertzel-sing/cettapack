# brag (base_rate_acceptance_game_pettachainer) per-query trace from S1 traced stdout (s1tr5 r1).
import re,sys
F=sys.argv[1] if len(sys.argv)>1 else '/hive/protomega/work/pln-s1/out/s1tr5/w1-examples/base_rate_acceptance_game_pettachainer.r1.stdout'
Q=[('Reliable',45/95),('Cheap',27/75),('HighVolume',53/85),('Fast',35/115),('Local',22/77),('Fragile',55/175)]
L=open(F,errors='replace').read().split('\n'); qi=0; num=r'([0-9.e-]+)'
print('# query threshold | events (line: kind values)')
print('== Q1',Q[0])
for i,l in enumerate(L,1):
    if l.startswith('is ') and 'should' in l:
        print('   RESULT L%d: %s'%(i,l.strip())); qi+=1
        if qi<len(Q): print('== Q%d'%(qi+1),Q[qi])
        continue
    m=re.match(r'\(cpu-fire CTVModusPonensFormula \(\(STV %s %s\) \(CTV \(STV 1.0 1.0\) \(STV 0.0 1.0\)\)\)\)'%(num,num),l)
    if m: s=float(m.group(1)); print('   L%d ACCEPT-MP a=%s/%s  %s'%(i,m.group(1),m.group(2),'PASS' if qi<len(Q) and s>=Q[qi][1] else 'below')); continue
    m=re.match(r'\(cpu-fire CTVInversionFormula \(\(STV %s %s\) (no-evidence|\(STV %s %s\))'%(num,num,num,num),l)
    if m: print('   L%d INV goodRate=%s/%s payRate=%s'%(i,m.group(1),m.group(2),m.group(3) if m.group(3)=='no-evidence' else m.group(4)+'/'+m.group(5)))
