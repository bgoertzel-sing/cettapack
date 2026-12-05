/* tvi3.h: opt-in interval (Frechet) ops for pln_kernel3.c (unknown dependence). Never emitted by export_kb3.py
   unless the pack carries (cettapack-contract interval-andor); main-path DAGs (L A B O M C V W P R X G) never reach
   iv_eval, so their output is unchanged. Strength intervals only; see docs/PLN_INTERVAL_ANDOR.md.
   Input interval of a child: its own [lo,hi] if it is an interval node; [0,1] if its confidence is 0 (unknown);
   else the point [s,s]. Point and confidence of I/J/N = the default A/B/M result (bit-exact formulas), so the point
   always lies in the interval; lo/hi are widened to include the point to absorb rounding.
   I k ch..  And fold:  [max(0, lo1+lo2-1), min(hi1, hi2)]
   J k ch..  Or fold:   [max(lo1, lo2), min(1, hi1+hi2)]
   N ch P N  MP s = p*a + n*(1-a) over the box a in [al,ah], p, n (c=0 -> [0,1]): min/max of the 8 corners
   K 2 x e   P(x | e) from intervals of x and e: [max(0, (xl+el-1)/el), min(1, xh/el)], el<=0 -> [0,1];
             point = midpoint, confidence = min(cx, ce). */
static TV ev(int i);
static void iv_in(int c, double *lo, double *hi){ Node *m=&nd[c];
  if(m->iv){ *lo=m->lo; *hi=m->hi; } else if(m->tv.c<=0.0){ *lo=0.0; *hi=1.0; } else { *lo=m->tv.s; *hi=m->tv.s; } }
static void iv_par(double s, double c, double *lo, double *hi){ if(c<=0.0){ *lo=0.0; *hi=1.0; } else { *lo=s; *hi=s; } }
static void iv_fix(Node *n, TV r){ if(n->lo>r.s) n->lo=r.s; if(n->hi<r.s) n->hi=r.s;
  if(n->lo<0.0){ n->lo=0.0; } if(n->hi>1.0){ n->hi=1.0; } n->iv=1; }
/* returns 0 = empty; ops other than I J N K are left exactly as before (r unchanged, not empty). */
static int iv_eval(Node *n, TV *r){ double l1,h1,l2,h2;
  switch(n->op){
  case 'I': *r=ev(n->ch[0]); iv_in(n->ch[0],&l1,&h1);
    for(int j=1;j<n->k;j++){ *r=AND(*r,ev(n->ch[j])); iv_in(n->ch[j],&l2,&h2); l1=mx(0.0,(l1+l2)-1.0); h1=mn(h1,h2); fires['I']++; }
    n->lo=l1; n->hi=h1; iv_fix(n,*r); return 1;
  case 'J': *r=ev(n->ch[0]); iv_in(n->ch[0],&l1,&h1);
    for(int j=1;j<n->k;j++){ *r=OR(*r,ev(n->ch[j])); iv_in(n->ch[j],&l2,&h2); l1=mx(l1,l2); h1=mn(1.0,h1+h2); fires['J']++; }
    n->lo=l1; n->hi=h1; iv_fix(n,*r); return 1;
  case 'N': { TV P={n->p[0],n->p[1]}, Q={n->p[2],n->p[3]}; double al,ah,pl,ph,ql,qh, lo=2.0, hi=-1.0;
    *r=MP(ev(n->ch[0]),P,Q); iv_in(n->ch[0],&al,&ah); iv_par(P.s,P.c,&pl,&ph); iv_par(Q.s,Q.c,&ql,&qh);
    for(int u=0;u<8;u++){ double a=u&1?ah:al, p=u&2?ph:pl, q=u&4?qh:ql, v=(p*a)+(q*(1.0-a)); if(v<lo) lo=v; if(v>hi) hi=v; }
    n->lo=lo; n->hi=hi; iv_fix(n,*r); fires['N']++; return 1; }
  case 'K': { TV x=ev(n->ch[0]), e=ev(n->ch[1]); iv_in(n->ch[0],&l1,&h1); iv_in(n->ch[1],&l2,&h2);
    if(l2>0.0){ n->lo=mx(0.0,((l1+l2)-1.0)/l2); n->hi=mn(1.0,h1/l2); } else { n->lo=0.0; n->hi=1.0; }
    r->s=(n->lo+n->hi)/2.0; r->c=mn(x.c,e.c); iv_fix(n,*r); fires['K']++; return 1; }
  default: return 1; } }
