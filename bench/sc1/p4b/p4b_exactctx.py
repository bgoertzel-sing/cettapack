"""p4b diagnostic (not on any served path): write a copy of export_kb3.py whose memo uses the plain exact-context rule,
to cross-check the production rule. Production (p4b) reuses an entry if D <= busy and busy is disjoint from U (the keys
of the node() results its sources hang on). This copy records R = every key the construction visited (cut, built or
reused, empty or not) and reuses an entry only if busy & R == D: the context a rebuild would see is then literally the
same, so the copy needs no argument about which proofs survive. Both must give the same values (they define the same
proof sets); the copy rebuilds more often, so its DAG is larger.
usage: p4b_exactctx.py EXPORT_KB3_PY OUT_PY"""
import sys
src=open(sys.argv[1]).read()
def rep(a,b):
    global src
    assert src.count(a)==1, a
    src=src.replace(a,b)
rep("MEMO={}; DEP=[set()]; UOF={}\n","MEMO={}; DEP=[set()]; UOF={}; VIS=[set()]\n")
rep("""    if key in busy: DEP[-1].add(key); return None
    for D,Uk,i,sr in MEMO.get(key,()):
        if D<=busy and busy.isdisjoint(Uk):
            DEP[-1].update(D)""","""    if key in busy: DEP[-1].add(key); VIS[-1].add(key); return None
    for D,Uk,i,sr in MEMO.get(key,()):
        if (busy&Uk)==D:
            DEP[-1].update(D); VIS[-1].update(Uk)""")
rep("UOF[i]=frozenset([key]); MEMO.setdefault(key,[]).append((frozenset(),UOF[i],i,None));","UOF[i]=frozenset([key]); MEMO.setdefault(key,[]).append((frozenset(),UOF[i],i,None)); VIS[-1].add(key);")
rep("    DEP.append(set())\n","    DEP.append(set()); VIS.append(set())\n")
rep("    D=DEP.pop(); D.discard(key); DEP[-1].update(D)\n","    D=DEP.pop(); D.discard(key); DEP[-1].update(D); R_=VIS.pop(); R_.add(key); VIS[-1].update(R_)\n")
rep("    Uk={key}\n    for s_ in src: ukeys(s_,Uk)\n    UOF[i]=Uk=frozenset(Uk)\n","    UOF[i]=Uk=frozenset(R_)\n")
rep("MEMO.clear(); DEP[:]=[set()]; UOF.clear();","MEMO.clear(); DEP[:]=[set()]; UOF.clear(); VIS[:]=[set()];")
open(sys.argv[2],'w').write(src)
