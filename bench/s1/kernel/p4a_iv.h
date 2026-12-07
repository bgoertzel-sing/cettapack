/* p4a_iv.h (P4A, t-2026-12-07-cettapack-sc-p4a-w2-intervals): outward-rounded interval arithmetic for the P4A kernel
   (pln_kernel4.c), specification p4a-iv-1 (docs/p4a-w2-intervals.md section 4). Kernel side only; the replayer
   (bench/sc1/cert/p4a_iv.py) implements the same specification independently with exact rationals.

   Directed rounding: dn(x) = the largest double <= x, up(x) = the smallest double >= x, for the exact result x of one
   operation on doubles. Computed with error-free transforms (TwoSum for +/-, the fma residual for * and /), then one
   nextafter when the residual points the wrong way. Below 2^-900 a product or quotient steps outward unconditionally
   (wider than dn/up, never narrower). Needs IEEE double, round to nearest, no -ffast-math, -ffp-contract=off.

   Why an outward interval of an expression contains the kernel's own double result: every operation the kernel does is
   RN(x op y), and RN, dn, up are monotone with dn(z) <= RN(z) <= up(z). If the double inputs lie in the input intervals,
   evaluating the same expression tree with dn at the lower and up at the upper endpoints (natural extension, each
   occurrence of a variable taken independently) encloses the double result as well as the real one. */
#include <math.h>
static double iv_rdn(double x){ return nextafter(x,-INFINITY); } static double iv_rup(double x){ return nextafter(x,INFINITY); }
static double add_dn(double a,double b){ double s=a+b, v=s-a, e=(a-(s-v))+(b-v); return e<0.0?iv_rdn(s):s; }
static double add_up(double a,double b){ double s=a+b, v=s-a, e=(a-(s-v))+(b-v); return e>0.0?iv_rup(s):s; }
static double sub_dn(double a,double b){ return add_dn(a,-b); } static double sub_up(double a,double b){ return add_up(a,-b); }
#define P4A_TINY 0x1p-900
static double mul_dn(double a,double b){ double p=a*b; if(a==0.0||b==0.0) return 0.0; if(fabs(p)<P4A_TINY) return iv_rdn(p); double e=fma(a,b,-p); return e<0.0?iv_rdn(p):p; }
static double mul_up(double a,double b){ double p=a*b; if(a==0.0||b==0.0) return 0.0; if(fabs(p)<P4A_TINY) return iv_rup(p); double e=fma(a,b,-p); return e>0.0?iv_rup(p):p; }
/* a/b with b > 0 */
static double div_dn(double a,double b){ double q=a/b; if(a==0.0) return 0.0; if(fabs(q)<P4A_TINY) return iv_rdn(q); double r=fma(-q,b,a); return r<0.0?iv_rdn(q):q; }
static double div_up(double a,double b){ double q=a/b; if(a==0.0) return 0.0; if(fabs(q)<P4A_TINY) return iv_rup(q); double r=fma(-q,b,a); return r>0.0?iv_rup(q):q; }
static double ivmn(double a,double b){ return a<b?a:b; } static double ivmx(double a,double b){ return a>b?a:b; }
typedef struct { double l, h; } Iv;
#define P4A_EPS_S 0x1p-51   /* |RN-evaluated p*a+n*(1-a) - its real value| <= 3u+4u^2 < 4u = 2^-51 for p, n, a in [0,1] (doc 4.2) */
#define P4A_K 32            /* subdivisions of the strength input for the confidence enclosure */
static double iv_iclip(double s){ return ivmx(0.000001, ivmn(0.999999, s)); }
/* x*(1-x) for x = iclip(s), s in S: natural extension [l*(1-h), h*(1-l)] */
static Iv iv_xx1(Iv S){ double l=iv_iclip(S.l), h=iv_iclip(S.h); Iv r={ mul_dn(l,sub_dn(1.0,h)), mul_up(h,sub_up(1.0,l)) }; return r; }
/* c2n(c) = (c*800)/(1-min(c,0.9999)): increasing in c */
static Iv iv_c2n(Iv C){ Iv r={ div_dn(mul_dn(C.l,800.0),sub_up(1.0,ivmn(C.l,0.9999))), div_up(mul_up(C.h,800.0),sub_dn(1.0,ivmn(C.h,0.9999))) }; return r; }
/* ivar(s,c) = (cs*(1-cs))/(c2n(c)+1) */
static Iv iv_ivar(Iv S, Iv C){ Iv x=iv_xx1(S), n=iv_c2n(C); Iv r={ div_dn(x.l,add_up(n.h,1.0)), div_up(x.h,add_dn(n.l,1.0)) }; return r; }
/* the MP strength (bsa*as)+(bsn*(1-as)) over as in A: the real affine value at the endpoints, outward, then +-2^-51 */
static Iv iv_mps(double ps,double ns,Iv A){
  double l1=add_dn(mul_dn(ps,A.l),mul_dn(ns,sub_dn(1.0,A.l))), l2=add_dn(mul_dn(ps,A.h),mul_dn(ns,sub_dn(1.0,A.h)));
  double h1=add_up(mul_up(ps,A.l),mul_up(ns,sub_up(1.0,A.l))), h2=add_up(mul_up(ps,A.h),mul_up(ns,sub_up(1.0,A.h)));
  Iv r={ sub_dn(ivmn(l1,l2),P4A_EPS_S), add_up(ivmx(h1,h2),P4A_EPS_S) }; if(r.l<0.0) r.l=0.0; if(r.h>1.0) r.h=1.0; return r; }
/* conf_from_var(s, V) over boxes; the V <= 0 branch (0.9999) is included when V.l <= 0 */
static Iv iv_cfv(Iv S, Iv V){ Iv mv=iv_xx1(S); Iv v={ ivmn(V.l,mv.l), ivmn(V.h,mv.h) }; Iv r;
  if(V.h<=0.0){ r.l=0.9999; r.h=0.9999; return r; }
  if(v.l<=0.0){ r.l=0.000001; r.h=1.0; }   /* cannot happen for PLN inputs (V and maxvar > 0); kept total */
  else { double ql=div_dn(mv.l,v.h), qh=div_up(mv.h,v.l); double nl=sub_dn(ql,1.0), nh=sub_up(qh,1.0);
    double lo = nl<=0.0 ? 0.000001 : ivmx(0.000001, div_dn(nl,add_up(nh,800.0)));
    double hi = nh<=0.0 ? 0.000001 : ivmx(0.000001, div_up(nh,add_dn(nl,800.0)));
    r.l=lo; r.h=hi; }
  if(V.l<=0.0){ r.l=ivmn(r.l,0.9999); r.h=ivmx(r.h,0.9999); }
  return r; }
/* mp_conf over a.s in A (one piece), a.c in C, constant branches (bsa,bca), (bsn,bcn); constants as the kernel computes them */
static Iv iv_mpc1(Iv A, Iv C, double bsa,double bca,double bsn,double bcn){
  double Va=ivar(bsa,bca), Vna=ivar(bsn,bcn); Iv Vz=iv_ivar(A,C); Iv sB=iv_mps(bsa,bsn,A);
  Iv as2={ mul_dn(A.l,A.l), mul_up(A.h,A.h) }; Iv om={ sub_dn(1.0,A.h), sub_up(1.0,A.l) }; Iv om2={ mul_dn(om.l,om.l), mul_up(om.h,om.h) };
  double d=bsa-bsn, d2=d*d, VV=Va+Vna;
  Iv T1={ mul_dn(as2.l,Va), mul_up(as2.h,Va) }, T2={ mul_dn(om2.l,Vna), mul_up(om2.h,Vna) };
  Iv T3={ mul_dn(d2,Vz.l), mul_up(d2,Vz.h) }, T4={ mul_dn(Vz.l,VV), mul_up(Vz.h,VV) };
  Iv V={ add_dn(T1.l,add_dn(T2.l,add_dn(T3.l,T4.l))), add_up(T1.h,add_up(T2.h,add_up(T3.h,T4.h))) };
  return iv_cfv(sB,V); }
/* the confidence of MP over the box (s in A, c in C): hull over P4A_K pieces of A (one piece if A is a point) */
static Iv iv_mpc(Iv A, Iv C, double bsa,double bca,double bsn,double bcn){
  int K = A.h>A.l ? P4A_K : 1; double w=A.h-A.l; Iv r={ 2.0, -1.0 };
  for(int k=0;k<K;k++){ double x0 = k==0 ? A.l : ivmn(A.l+(w*k)/K, A.h), x1 = k==K-1 ? A.h : ivmn(A.l+(w*(k+1))/K, A.h);
    Iv P={x0,x1}; Iv q=iv_mpc1(P,C,bsa,bca,bsn,bcn); if(q.l<r.l) r.l=q.l; if(q.h>r.h) r.h=q.h; }
  return r; }
