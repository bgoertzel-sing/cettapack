/* t_cert.c (p3a, t-2026-12-07-cettapack-sc-p3a-certificates): the kernel-side witness for a certificate.
   This is NOT the replayer. It is the proposer side: it links the in-process PLN kernel the router serves from (CeTTa
   src/cettapack_pln.c, included as source so that its static node table can be read after evaluation) and prints, for a
   pack's kb.dag/kb.map, what the kernel computed: per query its roots in Q order with the served value of each non-empty
   root, and per evaluated node its op, empty flag and (s, c) as exact hex floats. p3a_emit.py turns this into cert.json;
   bench/sc1/cert/p3a_replay.py (stdlib only, no kernel code) recomputes everything and accepts or rejects.
   usage: t_cert DAG MAP [--all]
   --all (p3b): after the queries, evaluate every node of the DAG, so that nodes the kernel skipped (the premise of an
          inversion it found inconsistent) have a witness too; the R lines (what the kernel serves) come first, unchanged
   output: LOAD n | Q qi k kb | R qi j root empty s c | W id op empty s c      (s, c printed with %a: exact bits)
   build:  gcc -O2 -ffp-contract=off -I<cetta>/src t_cert.c <cetta>/src/cettapack_export.c <cetta>/src/cettapack_cpx_term.c
           <cetta>/src/cettapack_cpx_util.c -lm      (the same flags and sources as t_ans.c; cettapack_pln.c is #included) */
#include "cettapack_pln.c"
int main(int argc, char **argv){
  if(argc<3){ fprintf(stderr,"usage: t_cert DAG MAP\n"); return 2; }
  int r=cpln_load(argv[1],argv[2]); printf("LOAD %d\n",r); if(r<0) return 1;
  for(int i=0;i<nq;i++){ CplnQ *q=&qs[i]; printf("Q %d %d %s\n",q->qi,q->k,q->kb?q->kb:"-");
    for(int j=0;j<q->k;j++){ int a=q->roots[j]; TV t=ev(a); if(bad){ printf("BAD\n"); return 3; }
      printf("R %d %d %d %d %a %a\n",q->qi,j,a,nd[a].empty,t.s,t.c); } }
  if(argc>3 && !strcmp(argv[3],"--all")){ for(int i=0;i<nn;i++){ ev(i); if(bad){ printf("BAD %d\n",i); return 3; } } }
  for(int i=0;i<nn;i++){ if(!nd[i].done) continue; printf("W %d %c %d %a %a\n",i,nd[i].op,nd[i].empty,nd[i].tv.s,nd[i].tv.c); }
  return 0; }
