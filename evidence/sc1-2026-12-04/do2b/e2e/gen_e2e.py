# e2e for patch 0014: same lookups after (A) cettapack_pln_load of the Python export and (B) cettapack_pln_export_load of the source
import sys,re,os
src,pydag,pymap,out=sys.argv[1:5]
qs=[]
for l in open(pymap):
    m=re.match(r'Q (\d+) (\S+) (.*) exp ',l)
    if m: qs.append((m.group(2),m.group(3)))
def body(load):
    s=[load]
    for k,st in qs:
        s.append('!(let $r (callPredicate (Predicate (cettapack_pln_answers "%s" "%s" $L))) $L)'%(k,st.replace('"','\\"')))
    return '\n'.join(s)+'\n'
open(out+'.A.metta','w').write(body('!(callPredicate (Predicate (cettapack_pln_load "%s" "%s")))'%(os.path.abspath(pydag),os.path.abspath(pymap))))
open(out+'.B.metta','w').write(body('!(callPredicate (Predicate (cettapack_pln_export_load "%s")))'%os.path.abspath(src)))
print(len(qs))
