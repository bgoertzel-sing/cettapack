/* pln_kernel3.c: demand-driven evaluator over export_kb3.py op DAG (unboxed TV, memoized).
   Ops: L leaf | A And left-fold | O Or-fold from (0,1) | M CTV modus ponens | R revision fold (higher-conf first) | X overlap: max conf | G Not (1-s, c)
   p2a P9: F BaseRateAcc fold (wsum+=s*c, csum+=c; (wsum/csum, csum/(csum+800))) | U inversion with node rates (V, rates = children 1, 2)
   p2b P5: J AndMarginalProjection (s, n/(n+800)), n = s*c2n(c) (tv_formulas.metta L120); not counted in the fires line */
#include <stdio.h>
#include <stdlib.h>
#include "tvf3.h"
typedef struct { char op; int k, *ch; double p[8]; TV tv; int done, empty; int iv, ivd, ivx; double lo, hi; } Node;
static Node *nd; static long fires[128];
static int n_empty(int i);
#include "tvi3.h"
static TV ev(int i){ Node*n=&nd[i]; if(n->done) return n->tv; TV r=n->tv;
  switch(n->op){
  case 'L': break;
  case 'A': r=ev(n->ch[0]); for(int j=1;j<n->k;j++){ r=AND(r,ev(n->ch[j])); fires['A']++; } break;
  case 'O': r=OR_ID; for(int j=0;j<n->k;j++){ r=OR(r,ev(n->ch[j])); fires['O']++; } break;
  case 'M': { TV P={n->p[0],n->p[1]}, N={n->p[2],n->p[3]}; r=MP(ev(n->ch[0]),P,N); fires['M']++; } break;
  case 'R': r=ev(n->ch[0]); for(int j=1;j<n->k;j++){ TV b=ev(n->ch[j]); r= r.c>=b.c? MERGE(r,b):MERGE(b,r); fires['R']++; } break;
  case 'B': r=ev(n->ch[0]); for(int j=1;j<n->k;j++){ r=OR(r,ev(n->ch[j])); fires['B']++; } break;
  case 'P': r=ORPROJ(ev(n->ch[0]),ev(n->ch[1])); fires['P']++; break;
  case 'C': { TV a={n->p[0],n->p[1]}, b={n->p[2],n->p[3]}, i={n->p[4],n->p[5]}; CTV c=IMPLCTV(a,b,i); r=MP(ev(n->ch[0]),c.pos,c.neg); fires['C']++; } break;
  case 'V': { TV a={n->p[0],n->p[1]}, b={n->p[2],n->p[3]}; CTV c={{n->p[4],n->p[5]},{n->p[6],n->p[7]}}, iv; if(!INV(a,b,c,&iv)){ n->empty=1; break; } r=MP(ev(n->ch[0]),iv.pos,iv.neg); fires['V']++; } break;
  case 'W': { TV a={n->p[0],n->p[1]}, b={n->p[2],n->p[3]}, i={n->p[4],n->p[5]}; CTV c=IMPLCTV(a,b,i), iv; if(!INV(a,b,c,&iv)){ n->empty=1; break; } r=MP(ev(n->ch[0]),iv.pos,iv.neg); fires['W']++; } break;
  case 'F': { double w=0.0, cs=0.0; for(int j=0;j<n->k;j++){ TV a=ev(n->ch[j]); w=w+(a.s*a.c); cs=cs+a.c; fires['F']++; } r.s=w/cs; r.c=cs/(cs+800.0); } break;
  case 'U': { TV a=ev(n->ch[1]), b=ev(n->ch[2]); CTV c={{n->p[0],n->p[1]},{n->p[2],n->p[3]}}, iv; if(!INV(a,b,c,&iv)){ n->empty=1; break; } r=MP(ev(n->ch[0]),iv.pos,iv.neg); fires['U']++; } break;
  case 'J': { TV a=ev(n->ch[0]); if(n_empty(n->ch[0])){ n->empty=1; break; } double cn=a.s*c2n(a.c); r.s=a.s; r.c=cn/(cn+800.0); } break;
  case 'G': { TV a=ev(n->ch[0]); if(n_empty(n->ch[0])){ n->empty=1; break; } r.s=1.0-a.s; r.c=a.c; fires['G']++; } break;
  case 'X': r=ev(n->ch[0]); for(int j=1;j<n->k;j++){ TV b=ev(n->ch[j]); if(b.c>r.c) r=b; fires['X']++; } break;
  default: if(!iv_eval(n,&r)) n->empty=1; break; }
  n->tv=r; n->done=1; return r; }
static int n_empty(int i){ return nd[i].empty; }
int main(int argc,char**argv){ FILE*f=argc>1?fopen(argv[1],"r"):stdin; if(!f){perror("open");return 2;}
  char t[4]; int N; if(fscanf(f,"%3s %d",t,&N)!=2||t[0]!='N') return 3; nd=calloc(N,sizeof(Node));
  while(fscanf(f,"%3s",t)==1){ int id; if(fscanf(f,"%d",&id)!=1) return 3;
    if(t[0]=='Q'){ int k; if(fscanf(f,"%d",&k)!=1) return 3; for(int j=0;j<k;j++){ int a; if(fscanf(f,"%d",&a)!=1) return 3; TV r=ev(a); int pi=nd[a].iv; if(!pi && iv_seen && !nd[a].empty){ double l,h; iv_of(a,&l,&h); pi=nd[a].ivx; } if(nd[a].empty) printf("Q %d %d empty\n",id,a); else if(pi) printf("Q %d %d %.17g %.17g %.17g %.17g\n",id,a,r.s,r.c,nd[a].lo,nd[a].hi); else printf("Q %d %d %.17g %.17g\n",id,a,r.s,r.c);} if(!k) printf("Q %d none\n",id); continue; }
    if(id<0||id>=N) return 4;
    Node*n=&nd[id]; n->op=t[0];
    if(t[0]=='L'){ if(fscanf(f,"%lf %lf",&n->tv.s,&n->tv.c)!=2) return 3; n->done=1; }
    else if(t[0]=='C'||t[0]=='W'||t[0]=='V'){ int np=t[0]=='V'?8:6; n->k=1; n->ch=malloc(sizeof(int)); if(fscanf(f,"%d",n->ch)!=1) return 3; for(int j=0;j<np;j++) if(fscanf(f,"%lf",&n->p[j])!=1) return 3; }
    else if(t[0]=='P'){ n->k=2; n->ch=malloc(2*sizeof(int)); if(fscanf(f,"%d %d",&n->ch[0],&n->ch[1])!=2) return 3; }
    else if(t[0]=='U'){ n->k=3; n->ch=malloc(3*sizeof(int)); if(fscanf(f,"%d %d %d %lf %lf %lf %lf",&n->ch[0],&n->ch[1],&n->ch[2],&n->p[0],&n->p[1],&n->p[2],&n->p[3])!=7) return 3; }
    else if(t[0]=='M'||t[0]=='N'){ n->k=1; n->ch=malloc(sizeof(int)); if(fscanf(f,"%d %lf %lf %lf %lf",n->ch,&n->p[0],&n->p[1],&n->p[2],&n->p[3])!=5) return 3; }
    else { if(fscanf(f,"%d",&n->k)!=1) return 3; n->ch=malloc(n->k*sizeof(int)); for(int j=0;j<n->k;j++) if(fscanf(f,"%d",&n->ch[j])!=1) return 3; } }
  fprintf(stderr,"fires A=%ld O=%ld B=%ld M=%ld C=%ld V=%ld W=%ld P=%ld R=%ld X=%ld G=%ld\n",fires['A'],fires['O'],fires['B'],fires['M'],fires['C'],fires['V'],fires['W'],fires['P'],fires['R'],fires['X'],fires['G']); if(fires['I']+fires['J']+fires['N']+fires['K']) fprintf(stderr,"ifires I=%ld J=%ld N=%ld K=%ld\n",fires['I'],fires['J'],fires['N'],fires['K']); return 0; }
