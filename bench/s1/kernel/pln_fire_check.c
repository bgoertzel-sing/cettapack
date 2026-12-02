/* Per-firing check of the C kernel arithmetic against MeTTa ground truth (trace v5 cpu-out).
 * Same formulas and operation order as pln_ref.py / tv_formulas.metta @ b0e24f9b. -O2 -ffp-contract=off */
#include <stdio.h>
#include <string.h>
typedef struct { double s, c; } TV;
static double mn(double a,double b){ return a<b?a:b; } static double mx(double a,double b){ return a>b?a:b; }
static double clip(double s){ return s<0.000001?0.000001:(s>0.999999?0.999999:s); }
static double c2n(double c){ return (c*800)/(1-(c<0.9999?c:0.9999)); }
static double var_(double s,double c){ double cs=clip(s); return cs*(1.0-cs)/(c2n(c)+1.0); }
static double cfv(double s,double V){ if(V<=0.0) return 0.9999; double cs=clip(s),mv=cs*(1.0-cs),v=V<mv?V:mv,nB=mv/v-1.0,r=nB/(nB+800.0); return r>0.000001?r:0.000001; }
static TV And(TV a,TV b){ TV r; r.s=a.s*b.s; if(a.c<=0.0||b.c<=0.0){r.c=0.0;return r;}
  double V1=var_(a.s,a.c),V2=var_(b.s,b.c); r.c=cfv(r.s,V1*V2+(V1*b.s*b.s+a.s*a.s*V2)); return r; }
static TV MP(TV a,TV p,TV n){ TV r; double Va=var_(p.s,p.c),Vna=var_(n.s,n.c),Vz=var_(a.s,a.c),d=p.s-n.s;
  r.s=p.s*a.s+n.s*(1.0-a.s); r.c=cfv(r.s,a.s*a.s*Va+((1.0-a.s)*(1.0-a.s)*Vna+(d*d*Vz+Vz*(Va+Vna)))); return r; }
static double nbs(double sa,double sb,double sb_a){ if(sa>=1.0) return sb; return mx(0.0,mn(1.0,(sb-sa*sb_a)/(1.0-sa))); }
static int ImplCTV(TV a,TV b,TV i,TV *o){ o[0]=i; o[1].s=nbs(a.s,b.s,i.s); o[1].c=0.25*mn(a.c,mn(b.c,i.c)); return 4; }
static double rvar(double p,double Vp,double sa,double Vsa,double q,double Vq){ double d1=sa/q,d2=p/q,d3=(p*sa)/(q*q); return d1*d1*Vp+(d2*d2*Vsa+d3*d3*Vq); }
static int Inv(int ha,TV a,int hb,TV b,TV p,TV n,TV *o){ (void)n;
  if(!ha||!hb) return 0;
  if(b.s<=0.0||b.s>=1.0){ o[0].s=o[0].c=o[1].s=o[1].c=0.0; return 4; }
  if(a.s>0.0){ double lo=mx(0.0,((a.s+b.s)-1.0)/a.s),hi=mn(1.0,b.s/a.s); if(!(lo<=p.s&&p.s<=hi)) return 0; }
  double Va=var_(p.s,p.c),Vsa=var_(a.s,a.c),Vsb=var_(b.s,b.c);
  double sp=mn(1.0,(p.s*a.s)/b.s),sn=mn(1.0,((1.0-p.s)*a.s)/(1.0-b.s));
  o[0].s=sp; o[0].c=cfv(sp,rvar(p.s,Va,a.s,Vsa,b.s,Vsb)); o[1].s=sn; o[1].c=cfv(sn,rvar(1.0-p.s,Va,a.s,Vsa,1.0-b.s,Vsb)); return 4; }
static int rd(FILE*f,TV*t){ return fscanf(f,"%lf %lf",&t->s,&t->c)==2; }
static int rdh(FILE*f,int*h,TV*t){ return fscanf(f,"%d",h)==1&&rd(f,t); }
int main(int argc,char**argv){ FILE*f=fopen(argv[1],"r"); char k[4]; long tot[128]={0},ok[128]={0},bad=0; if(!f) return 2;
  while(fscanf(f,"%3s",k)==1){ TV a,b,c,d,o[2],e[2]; int ha=1,hb=1,no=0,ne;
    switch(k[0]){
    case 'M': rd(f,&a);rd(f,&b);rd(f,&c); o[0]=MP(a,b,c); no=2; break;
    case 'A': rd(f,&a);rd(f,&b); o[0]=And(a,b); no=2; break;
    case 'P': rd(f,&a);rd(f,&b); o[0]=a;o[1]=b; no=4; break;
    case 'I': rdh(f,&ha,&a);rdh(f,&hb,&b);rd(f,&c); no=ImplCTV(a,b,c,o); break; /* no-evidence normalises to (0,0) */
    case 'V': rdh(f,&ha,&a);rdh(f,&hb,&b);rd(f,&c);rd(f,&d); no=Inv(ha,a,hb,b,c,d,o); break;
    case 'E': rdh(f,&ha,&a); if(ha){o[0]=a;no=2;} break;
    default: return 3; }
    if(fscanf(f,"%d",&ne)!=1) return 3; for(int i=0;i<ne/2;i++) rd(f,&e[i]);
    tot[(int)k[0]]++;
    int same=(ne==no); for(int i=0;same&&i<no/2;i++) same=(o[i].s==e[i].s&&o[i].c==e[i].c);
    if(same) ok[(int)k[0]]++; else if(bad++<5) printf("MISMATCH %c no=%d ne=%d got %.17g %.17g exp %.17g %.17g\n",k[0],no,ne,o[0].s,o[0].c,ne?e[0].s:0,ne?e[0].c:0); }
  const char*K="MAPIVE"; long T=0,O=0; for(int i=0;K[i];i++){ printf("%c %ld/%ld\n",K[i],ok[(int)K[i]],tot[(int)K[i]]); T+=tot[(int)K[i]]; O+=ok[(int)K[i]]; }
  printf("TOTAL %ld/%ld bit-exact (mismatch %ld)\n",O,T,bad); return bad?1:0; }
