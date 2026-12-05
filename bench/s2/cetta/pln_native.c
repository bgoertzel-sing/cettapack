/* pln_native.c: in-process wrapper over bench/s1/kernel/pln_kernel3.c, included verbatim (its CLI main is
   renamed) so the native CeTTa op and the CLI share one evaluator. Parser mirrors pln_kernel3 main(). */
#define main pln_kernel3_cli_main
#include "../../s1/kernel/pln_kernel3.c"
#undef main
#include "pln_native.h"
typedef struct { int id, k, *a; } QEnt;
static QEnt *qs; static int nq, Nn;
void pln_native_free(void){
  if(nd){ for(int i=0;i<Nn;i++) free(nd[i].ch); free(nd); nd=NULL; }
  for(int i=0;i<nq;i++) free(qs[i].a); free(qs); qs=NULL; nq=0; Nn=0; }
static int fail(int e){ pln_native_free(); return e; }
int pln_native_load(FILE*f){ pln_native_free(); char t[4]; int N;
  if(fscanf(f,"%3s %d",t,&N)!=2||t[0]!='N'||N<0) return fail(-3); Nn=N; nd=calloc(N?N:1,sizeof(Node));
  while(fscanf(f,"%3s",t)==1){ int id; if(fscanf(f,"%d",&id)!=1) return fail(-3);
    if(t[0]=='Q'){ int k; if(fscanf(f,"%d",&k)!=1||k<0) return fail(-3);
      qs=realloc(qs,(nq+1)*sizeof(QEnt)); QEnt*q=&qs[nq++]; q->id=id; q->k=k; q->a=malloc((k?k:1)*sizeof(int));
      for(int j=0;j<k;j++) if(fscanf(f,"%d",&q->a[j])!=1) return fail(-3); continue; }
    if(id<0||id>=N) return fail(-4);
    Node*n=&nd[id]; n->op=t[0];
    if(t[0]=='L'){ if(fscanf(f,"%lf %lf",&n->tv.s,&n->tv.c)!=2) return fail(-3); n->done=1; }
    else if(t[0]=='C'||t[0]=='W'||t[0]=='V'){ int np=t[0]=='V'?8:6; n->k=1; n->ch=malloc(sizeof(int)); if(fscanf(f,"%d",n->ch)!=1) return fail(-3); for(int j=0;j<np;j++) if(fscanf(f,"%lf",&n->p[j])!=1) return fail(-3); }
    else if(t[0]=='P'){ n->k=2; n->ch=malloc(2*sizeof(int)); if(fscanf(f,"%d %d",&n->ch[0],&n->ch[1])!=2) return fail(-3); }
    else if(t[0]=='M'||t[0]=='N'){ n->k=1; n->ch=malloc(sizeof(int)); if(fscanf(f,"%d %lf %lf %lf %lf",n->ch,&n->p[0],&n->p[1],&n->p[2],&n->p[3])!=5) return fail(-3); }
    else { if(fscanf(f,"%d",&n->k)!=1||n->k<0) return fail(-3); n->ch=malloc((n->k?n->k:1)*sizeof(int)); for(int j=0;j<n->k;j++) if(fscanf(f,"%d",&n->ch[j])!=1) return fail(-3); } }
  return nq; }
static QEnt *findq(int qi){ for(int i=0;i<nq;i++) if(qs[i].id==qi) return &qs[i]; return NULL; }
int pln_native_nanswers(int qi){ QEnt*q=findq(qi); return q?q->k:0; }
int pln_native_query(int qi,int j,double*s,double*c){ QEnt*q=findq(qi); if(!q||j<0||j>=q->k) return 0;
  int a=q->a[j]; if(a<0||a>=Nn) return -4; TV r=ev(a); if(nd[a].empty) return -1; *s=r.s; *c=r.c; return 1; }
