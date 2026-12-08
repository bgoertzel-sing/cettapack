# p4c review 1: summarise a served_run.sh output O (O.summ.out, O.table.md, O.served.out, O/*/log.txt):
# gate rounds PASS (3 per file), VIOLATION count, floor (min per-file speedup), served/kernel-exact, cost-gate KEEPs.
import sys,re,glob,os
O=sys.argv[1]
summ=open(O+'.summ.out').read().splitlines()
rows=[];seen=set()
for l in summ:
    c=[x.strip() for x in l.strip().strip('|').split('|')]
    if l.startswith('| e2e_') and len(c)>=5 and c[0] not in seen and set(c[4].split())<= {'PASS','FAIL'} and c[4]:
        seen.add(c[0]); rows.append(l)
eq=tot=0
for l in rows:
    c=[x.strip() for x in l.strip('|').split('|')]
    if len(c)>=5:
        toks=c[4].split(); tot+=3; eq+=sum(t=='PASS' for t in toks)
tab=open(O+'.table.md').read().splitlines()
sp=[float(m.group(1)) for l in tab for m in [re.search(r'\| ([0-9.]+)x \|',l)] if m and l.startswith('| ') and not l.startswith('| suite')]
srv=open(O+'.served.out').read()
m=re.search(r'kernel-exact ids: (\d+); live-served natively: (\d+)',srv)
viol=0
for f in glob.glob(O+'/*/log.txt'):
    viol+=open(f,errors='replace').read().count('VIOLATION')
keep=[]
for f in sorted(glob.glob(O+'/*/log.txt')):
    ls=[l for l in open(f,errors='replace') if 'COSTDEC' in l]
    if ls and ' KEEP ' in ls[-1]: keep.append(ls[-1].split()[1].replace('e2e_','')+':'+[t for t in ls[-1].split() if t.startswith('median=')][0][7:])
nw=re.search(r'not kernel-exact in the suite table: (\d+)',srv)
print(f"gates {eq}/{tot} PASS; VIOLATION {viol}; floor {min(sp) if sp else 'na'}x; served {m.group(2)}/{m.group(1)}; served-not-exact {nw.group(1) if nw else 'na'}; KEEP {len(keep)}: {' '.join(keep)}")
