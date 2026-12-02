/* Bit-exact C port of PeTTaChainer b0e24f9b tv_formulas.metta (L18-100, 337-360). */
#include <math.h>
typedef struct { double s, c; } TV;
static double mn(double a,double b){return a<b?a:b;} static double mx(double a,double b){return a>b?a:b;}
static double iclip(double s){ return mx(0.000001, mn(0.999999, s)); }
static double c2n(double c){ return (c*800)/(1-mn(c,0.9999)); }
static double ivar(double s,double c){ double cs=iclip(s); return (cs*(1.0-cs))/(c2n(c)+1.0); }
static double conf_from_var(double s,double V){ if(V<=0.0) return 0.9999;
  double cs=iclip(s), maxvar=cs*(1.0-cs), v=mn(V,maxvar), nB=maxvar/v-1.0; return mx(0.000001, nB/(nB+800.0)); }
static double mp_conf(double as,double ac,double bsa,double bca,double bsn,double bcn){
  double Va=ivar(bsa,bca), Vna=ivar(bsn,bcn), Vz=ivar(as,ac);
  double sB=(bsa*as)+(bsn*(1.0-as));
  double VarsB=((as*as)*Va)+((((1.0-as)*(1.0-as))*Vna)+((((bsa-bsn)*(bsa-bsn))*Vz)+(Vz*(Va+Vna))));
  return conf_from_var(sB,VarsB); }
static TV MP(TV a, TV p, TV n){ TV r={ (p.s*a.s)+(n.s*(1-a.s)), mp_conf(a.s,a.c,p.s,p.c,n.s,n.c) }; return r; }
static double prod_conf(double s1,double V1,double s2,double V2,double sB){
  double VarsB=(V1*V2)+((V1*(s2*s2))+((s1*s1)*V2)); return conf_from_var(sB,VarsB); }
static TV AND(TV i, TV a){ TV r={ i.s*a.s, (i.c<=0.0||a.c<=0.0)?0.0:prod_conf(i.s,ivar(i.s,i.c),a.s,ivar(a.s,a.c),i.s*a.s) }; return r; }
static TV MERGE(TV a, TV b){ double n1=c2n(a.c), n2=c2n(b.c), c=n1+n2; TV r;
  if(c<=0.0){ r.s=(a.s+b.s)/2; r.c=0.0; } else { r.s=((a.s*n1)+(b.s*n2))/c; r.c=c/(c+800); } return r; }
/* or-stv-fields (tv_formulas.metta); Or-fold identity element = (STV 0.0 1.0), verified canary3c. */
static TV OR(TV i, TV a){ TV r={ (i.s+a.s)-(i.s*a.s), (i.c<=0.0||a.c<=0.0)?0.0:prod_conf(1.0-i.s,ivar(i.s,i.c),1.0-a.s,ivar(a.s,a.c),(i.s+a.s)-(i.s*a.s)) }; return r; }
static const TV OR_ID={0.0,1.0};
/* CTV-producing formulas (tv_formulas.metta L157-170, 225-260, 285-330). */
typedef struct { TV pos, neg; } CTV;
static double neg_branch_s(double sa,double sb,double sba){ return sa>=1.0? sb : mx(0.0, mn(1.0, (sb-(sa*sba))/(1.0-sa))); }
static TV HNEG(TV a, TV b, TV i){ TV r={ neg_branch_s(a.s,b.s,i.s), 0.25*mn(a.c, mn(b.c, i.c)) }; return r; }
/* ImplicationCTVFormula, STV-implication case; no-evidence a/b must be passed as (0,0) (normalize-stv). */
static CTV IMPLCTV(TV a, TV b, TV i){ CTV r={ i, HNEG(a,b,i) }; return r; }
static int inv_consistent(double sa,double sb,double sab){ if(sa<=0.0||sb<=0.0) return 0;
  return (mx(0.0, ((sa+sb)-1.0)/sa) <= sab) && (sab <= mn(1.0, sb/sa)); }
static double ratio_var(double p,double Vp,double sa,double Vsa,double q,double Vq){
  double d1=sa/q, d2=p/q, d3=(p*sa)/(q*q); return ((d1*d1)*Vp)+(((d2*d2)*Vsa)+((d3*d3)*Vq)); }
/* CTVInversionFormula(a, b, CTV(b|a, b|~a)); returns 0 for (empty). Callers handle no-evidence -> empty. */
static int INV(TV a, TV b, CTV i, CTV *out){
  if(b.s<=0.0||b.s>=1.0){ CTV z={{0.0,0.0},{0.0,0.0}}; *out=z; return 1; }
  if(a.s>0.0 && !inv_consistent(a.s,b.s,i.pos.s)) return 0;
  double Va=ivar(i.pos.s,i.pos.c), Vsa=ivar(a.s,a.c), Vsb=ivar(b.s,b.c);
  double sp=mn(1.0,(i.pos.s*a.s)/b.s), sn=mn(1.0,((1.0-i.pos.s)*a.s)/(1.0-b.s));
  out->pos.s=sp; out->pos.c=conf_from_var(sp, ratio_var(i.pos.s,Va,a.s,Vsa,b.s,Vsb));
  out->neg.s=sn; out->neg.c=conf_from_var(sn, ratio_var(1.0-i.pos.s,Va,a.s,Vsa,1.0-b.s,Vsb)); return 1; }
/* OrProjection (tv_formulas.metta L130-146): residual of Or(e) given disjunct d. */
static TV ORPROJ(TV e, TV d){ TV r={0.0,0.0}; if(d.s>=1.0) return r;
  double den=1.0-d.s, su=mn(1.0, mx(0.0, (e.s-d.s)/den)), Ve=ivar(e.s,e.c), Vd=ivar(d.s,d.c), den2=den*den, sl=(1.0-e.s)/den2;
  double Vu=(Ve/den2)+((sl*sl)*Vd); r.s=su; r.c=(e.c<=0.0||d.c<=0.0)?0.0:conf_from_var(su,Vu); return r; }
