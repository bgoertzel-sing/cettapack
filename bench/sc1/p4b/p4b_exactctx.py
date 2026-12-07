"""p4b diagnostic (not on any served path): write a copy of export_kb3.py whose memo uses the plain exact-context rule,
to cross-check the production rule. Production (p4b) reuses an entry if D <= busy and busy is disjoint from U (the keys
of the non-empty results its construction took). This copy records R = every key the construction visited (cut, built
or reused, empty or not) and reuses an entry only if busy & R == D: the context a rebuild would see is then literally
the same, so the copy needs no argument about which proofs survive. Both must give the same values (they define the same
proof sets); the copy rebuilds more often, so its DAG is larger.
usage: p4b_exactctx.py EXPORT_KB3_PY OUT_PY"""
import sys
src=open(sys.argv[1]).read()
def rep(a,b):
    global src
    assert src.count(a)==1, a
    src=src.replace(a,b)
rep("MEMO={}; DEP=[set()]; USE=[set()]\n","MEMO={}; DEP=[set()]; USE=[set()]; VIS=[set()]\n")
rep("""    if key in busy: DEP[-1].add(key); return None
    for D,Uk,i,sr in MEMO.get(key,()):
        if D<=busy and busy.isdisjoint(Uk):
            DEP[-1].update(D); USE[-1].update(Uk)""","""    if key in busy: DEP[-1].add(key); VIS[-1].add(key); return None
    for D,Uk,i,sr in MEMO.get(key,()):
        if (busy&Uk)==D:
            DEP[-1].update(D); VIS[-1].update(Uk)""")
rep("MEMO.setdefault(key,[]).append((frozenset(),frozenset([key]),i,None)); USE[-1].add(key);","MEMO.setdefault(key,[]).append((frozenset(),frozenset([key]),i,None)); VIS[-1].add(key);")
rep("    DEP.append(set()); USE.append(set())\n","    DEP.append(set()); VIS.append(set())\n")
rep("Uk=USE.pop(); Uk.add(key)\n","Uk=VIS.pop(); Uk.add(key); VIS[-1].update(Uk)\n")
rep("append((frozenset(D),frozenset(Uk),i,list(src))); USE[-1].update(Uk);","append((frozenset(D),frozenset(Uk),i,list(src)));")
rep("MEMO.clear(); DEP[:]=[set()]; USE[:]=[set()];","MEMO.clear(); DEP[:]=[set()]; VIS[:]=[set()];")
open(sys.argv[2],'w').write(src)
