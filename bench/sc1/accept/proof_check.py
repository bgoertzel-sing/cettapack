"""v3.2 offline proof-text check: export each NAME with export_kb3.py, render proofs with proof_proto2.py, and count
how many (: PROOF STATEMENT appear verbatim in the chainer's plain r1 stdout of an accept.sh run (statement variables
alpha-renamed to $V0.. as the chainer prints them). usage: proof_check.py ACC_OUT NAME..   env IMG"""
import re,subprocess,sys,os
H=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.abspath(os.path.join(H,'..','..','..'))
A=sys.argv[1]; X=os.path.join(os.environ.get('IMG','/hive/protomega2/work/tmp/scp1/img2'),'examples')
PP=os.path.join(ROOT,'bench','s2','inproc','proof_proto2.py'); EXP=os.path.join(ROOT,'bench','s1','kernel','export_kb3.py')
names=sys.argv[2:]
def cv(s):
    ids={}
    return re.sub(r'\$[A-Za-z0-9_]+',lambda m:'$V%d'%ids.setdefault(m.group(0),len(ids)),s)
for n in names:
    E=os.path.join(A,'pcheck'); os.makedirs(E,exist_ok=True); dg=os.path.join(E,n+'.dag'); mpf=dg[:-4]+'.map'
    with open(dg,'w') as f: subprocess.run(['python3',EXP,os.path.join(X,n+'.metta'),mpf],stdout=f,stderr=subprocess.DEVNULL)
    out=subprocess.run(['python3',PP,dg,mpf],capture_output=True,text=True).stdout.splitlines()
    plain=open(os.path.join(A,'o','%s.plain.r1.out'%n)).read()
    ok=bad=0; miss=[]
    for l in out:
        t=l.split(' ',2)[2]
        # statement then proof: find the split by trying each balanced prefix
        d=0
        for j,ch in enumerate(t):
            d+=ch=='('; d-=ch==')'
            if d==0: break
        st,pr=t[:j+1],t[j+2:]
        if ('(: %s %s'%(pr,cv(st))) in plain or ('(: %s %s'%(pr,st)) in plain: ok+=1
        else: bad+=1; miss.append(l[:300])
    print(n,'match',ok,'miss',bad)
    for x in miss[:3]: print('   ',x)
