/* t_cc: C signature / cache check (sc-p1 Do 1/2b; review 1: full key + replay check).
   t_cc sig  PROGRAM [opts]        -> JSON like sigcache.py --sig-only (exporter = this C build)
   t_cc cc   PROGRAM CACHE [opts]  -> "HIT|MISS|NOREPLAY|ERR key sig_ms=.. export_ms=.. dag"
   t_cc put  PROGRAM CACHE --replay F [opts]  -> store sha256 of the captured replay file in the entry
   opts: --kernel F (cetta binary) --chainer DIR (PeTTaChainer image) --tvlib F --deny F --replay F --memo DIR
   cc/put default memo: CACHE/.idmemo
   p2h (t-2026-12-07-cettapack-sc-p2h-contracts): --decl REGISTRY adds key component "decl" (registry + the program's
   override PROGRAM-without-.metta.decl) and, on a MISS, writes the pack declaration (decl.json + manifest "p2h");
   --require CONTRACT [--use closed|open] checks it at load: "REFUSED key .. dag p2h=REASON p2h_us=.." (exit 0, like
   MISS/NOREPLAY), the caller runs the chainer. Without --decl nothing changes. */
#include <stdio.h>
#include <string.h>
typedef struct { const char *kernel, *chainer, *tvlib, *deny, *replay, *memo, *decl, *require, *use; } CpxOpt;
extern char cpx_p2h_reason[600]; extern double cpx_p2h_us;
int cpx_compile(const char *program, const char *cache, const CpxOpt *o, char *key_out, char *dag_out, char *map_out, double *ms_sig, double *ms_export);
int cpx_put_replay(const char *program, const char *cache, const CpxOpt *o, char *key_out);
int cpx_sig_json(const char *program, const CpxOpt *o, char *out, size_t n);
int main(int c, char **v){
  if(c<3){ fprintf(stderr,"usage: t_cc sig|cc|put PROGRAM [CACHE] [opts]\n"); return 2; }
  int sig=!strcmp(v[1],"sig"), i=sig?3:4; if(!sig&&c<4) return 2;
  CpxOpt o={0}; static char memo[4200];
  for(;i+1<c;i+=2){ const char *k=v[i], *x=v[i+1];
    if(!strcmp(k,"--kernel")) o.kernel=x; else if(!strcmp(k,"--chainer")) o.chainer=x; else if(!strcmp(k,"--tvlib")) o.tvlib=x;
    else if(!strcmp(k,"--deny")) o.deny=x; else if(!strcmp(k,"--replay")) o.replay=x; else if(!strcmp(k,"--memo")) o.memo=x;
    else if(!strcmp(k,"--decl")) o.decl=x; else if(!strcmp(k,"--require")) o.require=x; else if(!strcmp(k,"--use")) o.use=x;
    else { fprintf(stderr,"t_cc: unknown option %s\n",k); return 2; } }
  if(i<c){ fprintf(stderr,"t_cc: option without value\n"); return 2; }
  if(sig){ static char out[2000]; if(cpx_sig_json(v[2],&o,out,sizeof out)) return 1; puts(out); return 0; }
  if(!o.memo){ snprintf(memo,sizeof memo,"%s/.idmemo",v[3]); o.memo=memo; }
  char key[80], d[4300], m[4300]; double a=0,b=0;
  if(!strcmp(v[1],"put")){ int st=cpx_put_replay(v[2],v[3],&o,key); printf("%s %s\n",st?"ERR":"PUT",key); return st!=0; }
  int st=cpx_compile(v[2],v[3],&o,key,d,m,&a,&b);
  if(o.require&&o.decl){ /* p2h: the load check's verdict and its cost, after the dag field (callers read fields 1, 2 and 5) */
    printf("%s %s sig_ms=%.2f export_ms=%.2f %s p2h=%s p2h_us=%.1f\n",st==0?"HIT":st==1?"MISS":st==2?"NOREPLAY":st==3?"REFUSED":"ERR",key,a,b,d,
      cpx_p2h_us<0?"OK":cpx_p2h_reason,cpx_p2h_us); return st<0; }
  printf("%s %s sig_ms=%.2f export_ms=%.2f %s\n",st==0?"HIT":st==1?"MISS":st==2?"NOREPLAY":"ERR",key,a,b,d); return st<0; }
