/* cpx_cache.c: binding-time signature (same scheme as bench/sc1/sigcache.py) + on-disk export cache +
   in-process compile entry for the PLN kernel (sc-p1 Do 1/2b). */
#include "cpx_term.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <time.h>
#include <unistd.h>
#include <sys/stat.h>
int cpx_export(const char *text, Buf *dag, Buf *map, Buf *err);
/* ---- sha256 (FIPS 180-4) ---- */
typedef struct { uint32_t h[8]; uint64_t len; unsigned char b[64]; size_t n; } Sha;
static const uint32_t K256[64]={0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};
#define ROR(x,n) (((x)>>(n))|((x)<<(32-(n))))
static void sha_blk(Sha *s, const unsigned char *p){
  uint32_t w[64],a,b,c,d,e,f,g,h; for(int i=0;i<16;i++) w[i]=(uint32_t)p[4*i]<<24|(uint32_t)p[4*i+1]<<16|(uint32_t)p[4*i+2]<<8|p[4*i+3];
  for(int i=16;i<64;i++){ uint32_t s0=ROR(w[i-15],7)^ROR(w[i-15],18)^(w[i-15]>>3), s1=ROR(w[i-2],17)^ROR(w[i-2],19)^(w[i-2]>>10); w[i]=w[i-16]+s0+w[i-7]+s1; }
  a=s->h[0];b=s->h[1];c=s->h[2];d=s->h[3];e=s->h[4];f=s->h[5];g=s->h[6];h=s->h[7];
  for(int i=0;i<64;i++){ uint32_t t1=h+(ROR(e,6)^ROR(e,11)^ROR(e,25))+((e&f)^(~e&g))+K256[i]+w[i], t2=(ROR(a,2)^ROR(a,13)^ROR(a,22))+((a&b)^(a&c)^(b&c)); h=g;g=f;f=e;e=d+t1;d=c;c=b;b=a;a=t1+t2; }
  s->h[0]+=a;s->h[1]+=b;s->h[2]+=c;s->h[3]+=d;s->h[4]+=e;s->h[5]+=f;s->h[6]+=g;s->h[7]+=h;
}
static void sha_init(Sha *s){ static const uint32_t H0[8]={0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19}; memcpy(s->h,H0,32); s->len=0; s->n=0; }
static void sha_up(Sha *s, const void *v, size_t n){ const unsigned char *p=v; s->len+=n; while(n){ size_t k=64-s->n; if(k>n) k=n; memcpy(s->b+s->n,p,k); s->n+=k; p+=k; n-=k; if(s->n==64){ sha_blk(s,s->b); s->n=0; } } }
static void sha_hex(Sha *s, char out[65]){
  uint64_t bits=s->len*8; unsigned char pad=0x80, z=0; sha_up(s,&pad,1); while(s->n!=56) sha_up(s,&z,1);
  unsigned char L[8]; for(int i=0;i<8;i++) L[i]=(unsigned char)(bits>>(56-8*i)); sha_up(s,L,8);
  for(int i=0;i<8;i++) sprintf(out+8*i,"%08x",s->h[i]); out[64]=0;
}
static void sha_str(const void *p, size_t n, char out[65]){ Sha s; sha_init(&s); sha_up(&s,p,n); sha_hex(&s,out); }
static char *slurp(const char *path, size_t *n){
  FILE *f=fopen(path,"rb"); if(!f) return NULL; fseek(f,0,SEEK_END); long L=ftell(f); rewind(f);
  char *s=malloc(L+1); size_t r=fread(s,1,L,f); fclose(f); s[r]=0; if(n) *n=r; return s;
}
static void file_hash(const char *path, char out[65]){ if(!path||!*path){ sha_str("",0,out); return; } size_t n; char *s=slurp(path,&n); if(!s){ sha_str("",0,out); return; } sha_str(s,n,out); free(s); }
/* ---- signature: static = non-query forms + query position markers; dynamic = query forms ---- */
#ifndef CPX_VERSION
#define CPX_VERSION "cpx-export-1"
#endif
static T SYc(const char *s){ return cpx_sym(s,strlen(s)); }
static T hd(T t){ return cpx_is_tup(t)&&cpx_len(t)>0?cpx_at(t,0):-1; }
static int is_query(T f, T q, T col, T tst){
  if(!cpx_len(f)) return 0; T f0=cpx_at(f,0);
  if(f0==q) return 1;
  if(f0==col&&cpx_len(f)>1&&hd(cpx_at(f,1))==q) return 1;
  if(f0==tst&&cpx_len(f)>1&&(hd(cpx_at(f,1))==q||hd(cpx_at(f,1))==col)) return 1;
  return 0;
}
typedef struct { char sig[65], dyn[65], kb[65], exporter[65], kernel[65], tvlib[65], deny[65]; int n_static, n_query; } Sig;
static void kernel_id(char out[65]){
  const char *e=getenv("CETTAPACK_KERNEL_ID"); if(e&&*e){ sha_str(e,strlen(e),out); return; }
  struct stat st; char b[256]; if(stat("/proc/self/exe",&st)){ sha_str("unknown",7,out); return; }
  snprintf(b,sizeof b,"exe size=%lld mtime=%lld.%09ld ino=%llu",(long long)st.st_size,(long long)st.st_mtim.tv_sec,st.st_mtim.tv_nsec,(unsigned long long)st.st_ino); sha_str(b,strlen(b),out);
}
int cpx_signature(const char *text, const char *tvlib, const char *deny, Sig *o){
  cpx_term_reset(); T *fs; int n=cpx_parse(text,&fs); T q=SYc("query"), col=SYc("collapse"), tst=SYc("test");
  Sha st, dy; sha_init(&st); sha_init(&dy); Buf b={0}; int ns=0, nq=0;
  for(int i=0;i<n;i++){ T f=fs[i]; b.n=0;
    if(is_query(f,q,col,tst)){
      T x=f; while(cpx_is_tup(x)&&cpx_len(x)&&cpx_at(x,0)!=q){ if(cpx_len(x)<2){ x=-1; break; } x=cpx_at(x,1); }
      buf_puts(&b,"QUERY@"); if(x>=0&&cpx_is_tup(x)&&cpx_len(x)>2) cpx_S(&b,cpx_at(x,2)); else buf_puts(&b,"?");
      if(ns) sha_up(&st,"\n",1); sha_up(&st,b.p,b.n); ns++;
      b.n=0; cpx_S(&b,f); if(nq) sha_up(&dy,"\n",1); sha_up(&dy,b.p,b.n); nq++;
    } else { cpx_S(&b,f); if(ns) sha_up(&st,"\n",1); sha_up(&st,b.p?b.p:"",b.n); ns++; }
  }
  free(fs); buf_free(&b);
  sha_hex(&st,o->kb); sha_hex(&dy,o->dyn); sha_str(CPX_VERSION,strlen(CPX_VERSION),o->exporter); kernel_id(o->kernel); file_hash(tvlib,o->tvlib); file_hash(deny,o->deny);
  char js[512]; snprintf(js,sizeof js,"{\"deny\": \"%s\", \"exporter\": \"%s\", \"kb\": \"%s\", \"kernel\": \"%s\", \"tvlib\": \"%s\"}",o->deny,o->exporter,o->kb,o->kernel,o->tvlib);
  sha_str(js,strlen(js),o->sig); o->n_static=ns; o->n_query=nq; return 0;
}
/* ---- compile: signature -> cache hit, or export in-process and store ---- */
static double now_ms(void){ struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return t.tv_sec*1e3+t.tv_nsec/1e6; }
static int write_file(const char *path, const char *p, size_t n){ FILE *f=fopen(path,"wb"); if(!f) return -1; size_t w=fwrite(p,1,n,f); return fclose(f)||w!=n?-1:0; }
/* status: 0 = HIT, 1 = MISS (exported + stored), <0 error. dag/map paths go to dag_out/map_out (PATH_MAX). */
int cpx_compile(const char *program, const char *cache, const char *tvlib, const char *deny, char *key_out, char *dag_out, char *map_out, double *ms_sig, double *ms_export){
  double t0=now_ms(); size_t n; char *text=slurp(program,&n); if(!text) return -1;
  Sig s; cpx_signature(text,tvlib,deny,&s); snprintf(key_out,64,"%.32s-%.16s",s.sig,s.dyn); *ms_sig=now_ms()-t0; *ms_export=0;
  char dir[4096], man[4200]; snprintf(dir,sizeof dir,"%s/%s",cache,key_out); snprintf(man,sizeof man,"%s/manifest.json",dir);
  snprintf(dag_out,4200,"%s/kb.dag",dir); snprintf(map_out,4200,"%s/kb.map",dir);
  if(access(man,R_OK)==0){ free(text); return 0; }
  mkdir(cache,0700); char tmp[4200]; snprintf(tmp,sizeof tmp,"%s/.build-%d-%ld",cache,(int)getpid(),(long)time(NULL)); if(mkdir(tmp,0700)){ free(text); return -2; }
  double t1=now_ms(); Buf d={0}, m={0}, e={0}; cpx_export(text,&d,&m,&e); *ms_export=now_ms()-t1; free(text);
  char p[4300]; int bad=0;
  snprintf(p,sizeof p,"%s/kb.dag",tmp); bad|=write_file(p,d.p?d.p:"",d.n);
  snprintf(p,sizeof p,"%s/kb.map",tmp); bad|=write_file(p,m.p?m.p:"",m.n);
  snprintf(p,sizeof p,"%s/export.err",tmp); bad|=write_file(p,e.p?e.p:"",e.n);
  Buf j={0}; char t[1024];
  snprintf(t,sizeof t,"{\n \"components\": {\"deny\": \"%s\", \"exporter\": \"%s\", \"kb\": \"%s\", \"kernel\": \"%s\", \"tvlib\": \"%s\"},\n \"dyn\": \"%s\",\n \"export_ms\": %.3f,\n",s.deny,s.exporter,s.kb,s.kernel,s.tvlib,s.dyn,*ms_export); buf_puts(&j,t);
  snprintf(t,sizeof t," \"exporter_impl\": \"%s (in-process C)\",\n \"n_query\": %d,\n \"n_static\": %d,\n \"program\": \"%s\",\n \"sig\": \"%s\"\n}\n",CPX_VERSION,s.n_query,s.n_static,program,s.sig); buf_puts(&j,t);
  snprintf(p,sizeof p,"%s/manifest.json",tmp); bad|=write_file(p,j.p,j.n);
  buf_free(&d); buf_free(&m); buf_free(&e); buf_free(&j);
  if(bad) return -3;
  if(rename(tmp,dir)){ /* lost a race: the other writer's entry has the same key, use it */ }
  return 1;
}
