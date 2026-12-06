#!/usr/bin/env python3
"""p2c (t-2026-12-06-cettapack-sc-p2c-live): the in-process kernel (src/cettapack_pln.c of patch 0013) gets the ops that
bench/s1/kernel/pln_kernel3.c has and 0013 lacked: F (p2a P9 BaseRateAcc fold), U (p2a P9 inversion with node rates),
J (p2b P5 AndMarginalProjection). Same formulas and evaluation order as pln_kernel3.c. P7 needs no new op (its cpu
leaves are L, its query-compound MP is M). Without these ops a DAG with F/U/J made every lookup in the file fail
(bad=1 -> -2), so those queries fell back. U is also parsed with its own line layout (U id ch fa fb P0 P1 N0 N1).
usage: p2c_0013_delta.py src/cettapack_pln.c   (edits in place; refuses to run twice)"""
import sys
p = sys.argv[1]; s = open(p).read()
assert "case 'J':" not in s, 'already applied'
a = "  case 'X': r=ev(n->ch[0]); for(int j=1;j<n->k;j++){ TV b=ev(n->ch[j]); if(b.c>r.c) r=b; fires['X']++; } break;\n  default: bad=1; }\n"
assert s.count(a) == 1
b = ("  case 'X': r=ev(n->ch[0]); for(int j=1;j<n->k;j++){ TV b=ev(n->ch[j]); if(b.c>r.c) r=b; fires['X']++; } break;\n"
     "  /* p2c: F, U (p2a P9) and J (p2b P5), as in cettapack bench/s1/kernel/pln_kernel3.c */\n"
     "  case 'F': { double w=0.0, cs=0.0; for(int j=0;j<n->k;j++){ TV a=ev(n->ch[j]); w=w+(a.s*a.c); cs=cs+a.c; fires['F']++; } r.s=w/cs; r.c=cs/(cs+800.0); } break;\n"
     "  case 'U': { TV a=ev(n->ch[1]), b=ev(n->ch[2]); CTV c={{n->p[0],n->p[1]},{n->p[2],n->p[3]}}, iv; if(!INV(a,b,c,&iv)){ n->empty=1; break; } r=MP(ev(n->ch[0]),iv.pos,iv.neg); fires['U']++; } break;\n"
     "  case 'J': { TV a=ev(n->ch[0]); if(nd[n->ch[0]].empty){ n->empty=1; break; } double cn=a.s*c2n(a.c); r.s=a.s; r.c=cn/(cn+800.0); } break;\n"
     "  default: bad=1; }\n")
s = s.replace(a, b)
c = "    else if(t[0]=='M'){ n->k=1;"
assert s.count(c) == 1
d = ("    else if(t[0]=='U'){ n->k=3; n->ch=malloc(3*sizeof(int)); if(fscanf(f,\"%d %d %d %lf %lf %lf %lf\",&n->ch[0],&n->ch[1],&n->ch[2],&n->p[0],&n->p[1],&n->p[2],&n->p[3])!=7) return -3; }\n"
     + c)
s = s.replace(c, d)
open(p, 'w').write(s); print('p2c 0013 delta applied to', p)
