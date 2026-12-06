/* tvi3.h: opt-in interval (Frechet) ops for pln_kernel3.c (unknown dependence). Never emitted by export_kb3.py
   unless the pack carries (cettapack-contract interval-andor); main-path DAGs (L A B O M C V W P R X G) never reach
   iv_eval or iv_of, so their output is unchanged. Strength intervals only; see docs/PLN_INTERVAL_ANDOR.md.
   Point and confidence of I/J/N = the default A/B/M result (bit-exact formulas). The interval ops:
   I k ch..  And fold:  [max(0, lo1+lo2-1), min(hi1, hi2)]
   J k ch..  Or fold:   [max(lo1, lo2), min(1, hi1+hi2)]
   N ch P N  MP s = p*a + n*(1-a) over the box a in [al,ah], p, n (c=0 -> [0,1]): min/max of the 8 corners
   K 2 x e   P(x | e) from intervals of x and e: [max(0, (xl+el-1)/el), min(1, xh/el)], el<=0 -> [0,1];
             point = midpoint, confidence = min(cx, ce).
   Input interval of a child (iv_of): every op has a sound enclosure, computed lazily and only when an interval op
   (or a query over one) asks for it; see the table in docs/PLN_INTERVAL_ANDOR.md:
     L: [s,s], c=0 -> [0,1] | empty node -> [0,1] | A: as I | B, O: as J (O from [0,0]) | G: [1-hi, 1-lo]
     M, C, V, W: as N with their (constant) branch TVs | R: the revision fold applied to the lo ends and to the hi ends
     (a weighted mean with weights from the confidences only, so monotone) | X: the interval of the child it selects
     P: OrProjection is increasing in e and decreasing in d: [f(el,dh), f(eh,dl)], f(.,1) = 0 | other letters: [0,1].
   Rounding: every endpoint is rounded outward (lo down, hi up) at every op, by error-free transforms (TwoSum, fma
   residual) and nextafter: an exact result stays exact, an inexact one moves one ulp outward. lo/hi are then widened
   to include the point and clipped to [0,1]. */
static TV ev(int i);
static int iv_seen;
static double rdn(double x){ return nextafter(x,-INFINITY); } static double rup(double x){ return nextafter(x,INFINITY); }
/* a+b rounded down / up: s=RN(a+b), e = a+b-s exactly (TwoSum, Knuth). */
static double add_dn(double a,double b){ double s=a+b, v=s-a, e=(a-(s-v))+(b-v); return e<0.0?rdn(s):s; }
static double add_up(double a,double b){ double s=a+b, v=s-a, e=(a-(s-v))+(b-v); return e>0.0?rup(s):s; }
static double sub_dn(double a,double b){ return add_dn(a,-b); } static double sub_up(double a,double b){ return add_up(a,-b); }
/* a*b rounded down / up: e = a*b-p exactly by fma unless p is tiny (then step outward unconditionally); a zero
   factor gives an exact 0. */
#define IV_TINY 0x1p-900
static double mul_dn(double a,double b){ double p=a*b; if(a==0.0||b==0.0) return 0.0; if(fabs(p)<IV_TINY) return rdn(p); double e=fma(a,b,-p); return e<0.0?rdn(p):p; }
static double mul_up(double a,double b){ double p=a*b; if(a==0.0||b==0.0) return 0.0; if(fabs(p)<IV_TINY) return rup(p); double e=fma(a,b,-p); return e>0.0?rup(p):p; }
/* a/b, b>0, rounded down / up: r = a-q*b exactly by fma (the division residual is representable). */
static double div_dn(double a,double b){ double q=a/b; if(a==0.0) return 0.0; if(fabs(q)<IV_TINY) return rdn(q); double r=fma(-q,b,a); return r<0.0?rdn(q):q; }
static double div_up(double a,double b){ double q=a/b; if(a==0.0) return 0.0; if(fabs(q)<IV_TINY) return rup(q); double r=fma(-q,b,a); return r>0.0?rup(q):q; }
static void iv_of(int c, double *lo, double *hi);
static void iv_in(int c, double *lo, double *hi){ iv_of(c,lo,hi); }
static void iv_par(double s, double c, double *lo, double *hi){ if(c<=0.0||s<0.0||s>1.0){ *lo=0.0; *hi=1.0; } else { *lo=s; *hi=s; } }
static void iv_fix(Node *n, TV r){ if(n->lo>r.s) n->lo=r.s; if(n->hi<r.s) n->hi=r.s;
  if(n->lo<0.0){ n->lo=0.0; } if(n->hi>1.0){ n->hi=1.0; } if(n->lo!=n->lo){ n->lo=0.0; } if(n->hi!=n->hi){ n->hi=1.0; } n->ivd=1; }
/* Frechet And / Or of two intervals, outward rounded. */
/* a+b-1 rounded down, one rounding: s+e = a+b exactly (TwoSum); s-1 is exact for s in [0.5, 2] (Sterbenz), and for
   s < 0.5 the result is negative (|e| <= ulp(s)/2). Used for the And lower end and the K numerator. */
static double sum_m1_dn(double a,double b){ double s=a+b, v=s-a, e=(a-(s-v))+(b-v); return s<0.5? -1.0 : add_dn(s-1.0,e); }
static void iv_and(double *l1,double *h1,double l2,double h2){ *l1=mx(0.0,sum_m1_dn(*l1,l2)); *h1=mn(*h1,h2); }
static void iv_or(double *l1,double *h1,double l2,double h2){ *l1=mx(*l1,l2); *h1=mn(1.0,add_up(*h1,h2)); }
/* p*a + n*(1-a) over the box [al,ah] x [pl,ph] x [nl,nh] (multilinear: extremes at the corners), outward rounded. */
static void iv_mp(double al,double ah,TV P,TV Q,double *lo,double *hi){ double pl,ph,ql,qh; *lo=2.0; *hi=-1.0;
  iv_par(P.s,P.c,&pl,&ph); iv_par(Q.s,Q.c,&ql,&qh);
  int du=(al!=ah)|((pl!=ph)<<1)|((ql!=qh)<<2);  /* corners that differ; a degenerate side is visited once */
  for(int u=0;u<8;u++){ if(u&~du) continue; double a=u&1?ah:al, p=u&2?ph:pl, q=u&4?qh:ql;
    double vl=add_dn(mul_dn(p,a),mul_dn(q,sub_dn(1.0,a))), vh=add_up(mul_up(p,a),mul_up(q,sub_up(1.0,a)));
    if(vl<*lo){ *lo=vl; }
    if(vh>*hi){ *hi=vh; } } }
/* returns 0 = empty; ops other than I J N K are left exactly as before (r unchanged, not empty). */
static int iv_eval(Node *n, TV *r){ double l1,h1,l2,h2; iv_seen=1;
  switch(n->op){
  case 'I': *r=ev(n->ch[0]); iv_in(n->ch[0],&l1,&h1);
    for(int j=1;j<n->k;j++){ *r=AND(*r,ev(n->ch[j])); iv_in(n->ch[j],&l2,&h2); iv_and(&l1,&h1,l2,h2); fires['I']++; }
    n->lo=l1; n->hi=h1; n->iv=1; n->ivx=1; iv_fix(n,*r); return 1;
  case 'J': *r=ev(n->ch[0]); iv_in(n->ch[0],&l1,&h1);
    for(int j=1;j<n->k;j++){ *r=OR(*r,ev(n->ch[j])); iv_in(n->ch[j],&l2,&h2); iv_or(&l1,&h1,l2,h2); fires['J']++; }
    n->lo=l1; n->hi=h1; n->iv=1; n->ivx=1; iv_fix(n,*r); return 1;
  case 'N': { TV P={n->p[0],n->p[1]}, Q={n->p[2],n->p[3]}; double al,ah;
    *r=MP(ev(n->ch[0]),P,Q); iv_in(n->ch[0],&al,&ah); iv_mp(al,ah,P,Q,&n->lo,&n->hi);
    n->iv=1; n->ivx=1; iv_fix(n,*r); fires['N']++; return 1; }
  case 'K': { TV x=ev(n->ch[0]), e=ev(n->ch[1]); iv_in(n->ch[0],&l1,&h1); iv_in(n->ch[1],&l2,&h2);
    if(l2>0.0){ double num=sum_m1_dn(l1,l2); n->lo=num<=0.0?0.0:div_dn(num,l2); n->hi=mn(1.0,div_up(h1,l2)); }
    else { n->lo=0.0; n->hi=1.0; }
    r->s=(n->lo+n->hi)/2.0; r->c=mn(x.c,e.c); n->iv=1; n->ivx=1; iv_fix(n,*r); fires['K']++; return 1; }
  default: return 1; } }
/* Sound enclosure of any node's strength (memoized in lo/hi/ivd; ivx = an interval op is at or below the node).
   Only called from iv_eval and from the query printer when iv_seen: the default path never reaches it. */
static void iv_of(int c, double *lo, double *hi){ Node *m=&nd[c]; TV t=ev(c);
  if(m->ivd){ *lo=m->lo; *hi=m->hi; return; }
  double l=0.0, h=1.0, l2, h2; int x=0;
  if(m->empty){ l=0.0; h=1.0; }
  else switch(m->op){
  case 'L': if(t.c<=0.0){ l=0.0; h=1.0; } else { l=t.s; h=t.s; } break;
  case 'A': iv_of(m->ch[0],&l,&h); x|=nd[m->ch[0]].ivx;
    for(int j=1;j<m->k;j++){ iv_of(m->ch[j],&l2,&h2); x|=nd[m->ch[j]].ivx; iv_and(&l,&h,l2,h2); } break;
  case 'B': iv_of(m->ch[0],&l,&h); x|=nd[m->ch[0]].ivx;
    for(int j=1;j<m->k;j++){ iv_of(m->ch[j],&l2,&h2); x|=nd[m->ch[j]].ivx; iv_or(&l,&h,l2,h2); } break;
  case 'O': l=0.0; h=0.0;
    for(int j=0;j<m->k;j++){ iv_of(m->ch[j],&l2,&h2); x|=nd[m->ch[j]].ivx; iv_or(&l,&h,l2,h2); } break;
  case 'G': iv_of(m->ch[0],&l2,&h2); x=nd[m->ch[0]].ivx; l=sub_dn(1.0,h2); h=sub_up(1.0,l2); break;
  case 'M': case 'C': case 'V': case 'W': { TV P, Q; double al, ah;
    if(m->op=='M'){ P.s=m->p[0]; P.c=m->p[1]; Q.s=m->p[2]; Q.c=m->p[3]; }
    else if(m->op=='C'){ TV a={m->p[0],m->p[1]}, b={m->p[2],m->p[3]}, i={m->p[4],m->p[5]}; CTV cc=IMPLCTV(a,b,i); P=cc.pos; Q=cc.neg; }
    else if(m->op=='V'){ TV a={m->p[0],m->p[1]}, b={m->p[2],m->p[3]}; CTV cc={{m->p[4],m->p[5]},{m->p[6],m->p[7]}}, iv; if(!INV(a,b,cc,&iv)) break; P=iv.pos; Q=iv.neg; }
    else { TV a={m->p[0],m->p[1]}, b={m->p[2],m->p[3]}, i={m->p[4],m->p[5]}; CTV cc=IMPLCTV(a,b,i), iv; if(!INV(a,b,cc,&iv)) break; P=iv.pos; Q=iv.neg; }
    iv_of(m->ch[0],&al,&ah); x=nd[m->ch[0]].ivx; iv_mp(al,ah,P,Q,&l,&h); } break;
  case 'R': { TV r=ev(m->ch[0]); iv_of(m->ch[0],&l,&h); x|=nd[m->ch[0]].ivx;
    for(int j=1;j<m->k;j++){ TV b=ev(m->ch[j]); iv_of(m->ch[j],&l2,&h2); x|=nd[m->ch[j]].ivx;
      double n1=c2n(r.c), n2=c2n(b.c);  /* MERGE's weights; s is (s1*n1+s2*n2)/(n1+n2), or the mean if n1+n2 <= 0 */
      if(n1+n2<=0.0){ l=mul_dn(add_dn(l,l2),0.5); h=mul_up(add_up(h,h2),0.5); }
      else { l=div_dn(add_dn(mul_dn(l,n1),mul_dn(l2,n2)),add_up(n1,n2)); h=div_up(add_up(mul_up(h,n1),mul_up(h2,n2)),add_dn(n1,n2)); }
      r= r.c>=b.c? MERGE(r,b):MERGE(b,r); } } break;
  case 'X': { TV r=ev(m->ch[0]); int s=0; for(int j=1;j<m->k;j++){ TV b=ev(m->ch[j]); if(b.c>r.c){ r=b; s=j; } }
    iv_of(m->ch[s],&l,&h); x=nd[m->ch[s]].ivx; } break;
  case 'P': { double el,eh,dl,dh; iv_of(m->ch[0],&el,&eh); iv_of(m->ch[1],&dl,&dh); x=nd[m->ch[0]].ivx|nd[m->ch[1]].ivx;
    if(dh>=1.0) l=0.0; else { double num=sub_dn(el,dh); l=num<=0.0?0.0:div_dn(num,sub_up(1.0,dh)); }
    if(dl>=1.0) h=0.0; else { double num=sub_up(eh,dl); h=num<=0.0?0.0:mn(1.0,div_up(num,sub_dn(1.0,dl))); } } break;
  default: l=0.0; h=1.0; break; }
  m->lo=l; m->hi=h; m->ivx=x; iv_fix(m,t); *lo=m->lo; *hi=m->hi; }
