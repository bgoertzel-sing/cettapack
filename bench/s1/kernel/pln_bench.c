#define _POSIX_C_SOURCE 199309L
/* PLN demand/supply kernel prototype v2 (S1). Unboxed (s,c) doubles; arithmetic mirrors
 * PeTTaChainer tv_formulas.metta @ b0e24f9b (And left fold, CTVModusPonens).
 * Demand: DFS from query atoms over rules-by-conclusion, marks active subgraph (cycle-safe).
 * Supply: memoised bottom-up evaluation over the active subgraph only; an atom is supported
 * if it is a fact or some rule has all premises supported. One answer per supported rule.
 * Build: gcc -O2 -ffp-contract=off -std=c11 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
typedef struct { double s, c; } TV;
static double clip(double s){ return s<0.000001?0.000001:(s>0.999999?0.999999:s); }
static double c2n(double c){ return (c*800)/(1-(c<0.9999?c:0.9999)); }
static double var_(double s,double c){ double cs=clip(s); return cs*(1.0-cs)/(c2n(c)+1.0); }
static double conf_from_var(double s,double V){ if(V<=0.0) return 0.9999; double cs=clip(s),mv=cs*(1.0-cs),v=V<mv?V:mv,nB=mv/v-1.0,r=nB/(nB+800.0); return r>0.000001?r:0.000001; }
static TV And(TV a,TV b){ TV r; r.s=a.s*b.s; if(a.c<=0.0||b.c<=0.0){r.c=0.0;return r;}
  double V1=var_(a.s,a.c),V2=var_(b.s,b.c); r.c=conf_from_var(r.s,V1*V2+(V1*b.s*b.s+a.s*a.s*V2)); return r; }
static TV MP(TV a,TV p,TV n){ TV r; double Va=var_(p.s,p.c),Vna=var_(n.s,n.c),Vz=var_(a.s,a.c),d=p.s-n.s;
  r.s=p.s*a.s+n.s*(1.0-a.s);
  r.c=conf_from_var(r.s,a.s*a.s*Va+((1.0-a.s)*(1.0-a.s)*Vna+(d*d*Vz+Vz*(Va+Vna)))); return r; }
typedef struct { int concl, np, *prem; TV pos, neg; } Rule;
typedef struct { int isfact, demanded, state; /*0 unvisited,1 in progress,2 done*/ int supported; TV tv; int *rules, nr, cr; } Atom;
static Atom *A; static int na, capa; static Rule *R; static int nrule, capr;
static long fires_and, fires_mp, demanded_n, rules_demanded;
static Atom *atom(int id){ if(id>=capa){ int nc=capa?capa*2:1024; while(nc<=id) nc*=2; A=realloc(A,nc*sizeof(Atom)); memset(A+capa,0,(nc-capa)*sizeof(Atom)); capa=nc; } if(id>=na) na=id+1; return &A[id]; }
static void demand(int id){ Atom *x=&A[id]; if(x->demanded) return; x->demanded=1; demanded_n++;
  for(int k=0;k<x->nr;k++){ Rule *r=&R[x->rules[k]]; rules_demanded++; for(int i=0;i<r->np;i++) demand(r->prem[i]); } }
/* supply: first supported derivation per atom is its message (cached); cycles -> unsupported */
static int supply(int id){ Atom *x=&A[id]; if(x->state==2) return x->supported; if(x->state==1) return 0;
  x->state=1; if(x->isfact){ x->supported=1; x->state=2; return 1; }
  for(int k=0;k<x->nr && !x->supported;k++){ Rule *r=&R[x->rules[k]]; int ok=1;
    for(int i=0;i<r->np&&ok;i++) ok=supply(r->prem[i]);
    if(!ok) continue; TV a=A[r->prem[0]].tv; for(int i=1;i<r->np;i++){ a=And(a,A[r->prem[i]].tv); fires_and++; }
    x->tv=MP(a,r->pos,r->neg); fires_mp++; x->supported=1; }
  x->state=2; return x->supported; }
static int answers(int id,TV *out){ Atom *x=&A[id]; int n=0; if(x->isfact) out[n++]=x->tv;
  for(int k=0;k<x->nr;k++){ Rule *r=&R[x->rules[k]]; int ok=1; for(int i=0;i<r->np&&ok;i++) ok=supply(r->prem[i]);
    if(!ok) continue; TV a=A[r->prem[0]].tv; for(int i=1;i<r->np;i++){ a=And(a,A[r->prem[i]].tv); fires_and++; }
    out[n++]=MP(a,r->pos,r->neg); fires_mp++; } return n; }
int main(int argc,char**argv){ FILE*f=argc>1?fopen(argv[1],"r"):stdin; char t[4]; int q[256],nq=0;
  if(!f){perror("open");return 2;}
  while(fscanf(f,"%3s",t)==1){ int id; if(fscanf(f,"%d",&id)!=1) return 3;
    if(t[0]=='F'){ Atom*x=atom(id); x->isfact=1; if(fscanf(f,"%lf %lf",&x->tv.s,&x->tv.c)!=2) return 3; }
    else if(t[0]=='R'){ if(nrule==capr){ capr=capr?capr*2:1024; R=realloc(R,capr*sizeof(Rule)); }
      Rule*r=&R[nrule]; r->concl=id; if(fscanf(f,"%d",&r->np)!=1) return 3; r->prem=malloc(r->np*sizeof(int));
      for(int i=0;i<r->np;i++){ if(fscanf(f,"%d",&r->prem[i])!=1) return 3; atom(r->prem[i]); }
      if(fscanf(f,"%lf %lf %lf %lf",&r->pos.s,&r->pos.c,&r->neg.s,&r->neg.c)!=4) return 3;
      Atom*x=atom(id); if(x->nr==x->cr){ x->cr=x->cr?x->cr*2:2; x->rules=realloc(x->rules,x->cr*sizeof(int)); } x->rules[x->nr++]=nrule++; }
    else if(t[0]=='Q'){ atom(id); if(nq<256) q[nq++]=id; } }
  { const char*e=getenv("BENCH_REPS"); int reps=e?atoi(e):0;
    if(reps>0){ struct timespec t0,t1; volatile double sink=0; TV o[64];
      clock_gettime(CLOCK_MONOTONIC,&t0);
      for(int k=0;k<reps;k++){ for(int j=0;j<na;j++){ A[j].demanded=0; A[j].state=0; A[j].supported=0; }
        for(int i=0;i<nq;i++) demand(q[i]);
        for(int i=0;i<nq;i++){ int n=answers(q[i],o); if(n) sink+=o[0].c; } }
      clock_gettime(CLOCK_MONOTONIC,&t1);
      double ns=(t1.tv_sec-t0.tv_sec)*1e9+(t1.tv_nsec-t0.tv_nsec);
      fprintf(stderr,"BENCH reps=%d ns_per_batch=%.1f sink=%g\n",reps,ns/reps,(double)sink);
      for(int j=0;j<na;j++){ A[j].demanded=0; A[j].state=0; A[j].supported=0; }
      fires_and=fires_mp=demanded_n=rules_demanded=0; } }
  for(int i=0;i<nq;i++) demand(q[i]);
  for(int i=0;i<nq;i++){ TV out[64]; int n=answers(q[i],out); printf("Q %d n=%d",q[i],n);
    for(int j=0;j<n;j++) printf(" (STV %.17g %.17g)",out[j].s,out[j].c); printf("\n"); }
  fprintf(stderr,"atoms=%d rules=%d demanded_atoms=%ld demanded_rule_visits=%ld fires_and=%ld fires_mp=%ld\n",na,nrule,demanded_n,rules_demanded,fires_and,fires_mp); return 0; }
