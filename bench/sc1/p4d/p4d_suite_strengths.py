
import re, statistics, sys
P='/home/openclaw/research-agent/projects/cettapack/scratch/'
files=[l.strip() for l in open(P+'p2c/suite_files.txt') if l.strip()]
stv=[]; ctvp=[]; ctvn=[]; nf=0
for f in files:
    try: t=open(P+'p2b/img/'+f).read()
    except Exception: continue
    nf+=1
    t2=re.sub(r';[^\n]*','',t)
    for m in re.finditer(r'\(CTV \(STV ([0-9.]+) ([0-9.]+)\) \(STV ([0-9.]+) ([0-9.]+)\)\)', t2):
        ctvp.append(float(m.group(1))); ctvn.append(float(m.group(3)))
    t3=re.sub(r'\(CTV \(STV [0-9.]+ [0-9.]+\) \(STV [0-9.]+ [0-9.]+\)\)','',t2)
    for m in re.finditer(r'\(STV ([0-9.]+) ([0-9.]+)\)', t3): stv.append(float(m.group(1)))
def desc(xs):
    if not xs: return 'none'
    return 'n=%d  =1.0: %.0f%%  [0.5,0.95]: %.0f%%  <0.5: %.0f%%  median %.3g' % (len(xs), 100*sum(x==1.0 for x in xs)/len(xs), 100*sum(0.5<=x<=0.95 for x in xs)/len(xs), 100*sum(x<0.5 for x in xs)/len(xs), statistics.median(xs))
print('suite files read', nf, 'of', len(files))
print('STV strengths (facts and rule TVs outside CTV):', desc(stv))
print('CTV P-branch strengths:', desc(ctvp))
print('CTV N-branch strengths:', desc(ctvn), ' N=0.0: %d' % sum(x==0.0 for x in ctvn))
gains=[abs(a-b) for a,b in zip(ctvp,ctvn)]; print('CTV gains |P-N|:', desc(gains))
