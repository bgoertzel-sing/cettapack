/* t_ans.c (p2c): the in-process kernel's answers (CeTTa src/cettapack_pln.c, patch 0013 + 0014) for every query of a map.
   usage: t_ans load DAG MAP          answers from a python-exported DAG/map (cpln_load, the router's path)
          t_ans export PROGRAM MAP    answers after the in-process C export of PROGRAM (cpln_export_load_file, patch 0014);
                                      MAP (the python map) only supplies the query list (Q qi kb stmt exp ...)
   prints per query: 'Q qi n' then 'A qi j <s %.17g> <c %.17g> <bound atom>' per answer (n = cpln_answers' return).
   build: gcc -O2 -ffp-contract=off -I<cetta>/src t_ans.c <cetta>/src/cettapack_pln.c <cetta>/src/cettapack_export.c
          <cetta>/src/cettapack_cpx_term.c <cetta>/src/cettapack_cpx_util.c -lm */
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "cettapack_pln.h"
int main(int argc, char **argv){
  if(argc<4){ fprintf(stderr,"usage\n"); return 2; }
  int r;
  if(!strcmp(argv[1],"load")) r=cpln_load(argv[2],argv[3]);
  else { char *err=NULL; r=cpln_export_load_file(argv[2],&err); free(err); }
  printf("LOAD %d\n",r); if(r<0) return 1;
  FILE *m=fopen(argv[3],"r"); if(!m) return 3; char *line=NULL; size_t cap=0;
  while(getline(&line,&cap,m)>0){
    int qi,a=0; char kb[256]; if(strncmp(line,"Q ",2)) continue;
    if(sscanf(line,"Q %d %255s %n",&qi,kb,&a)<2||!a) continue;
    char *s=line+a, *e=strstr(s," exp "); if(!e) continue; *e=0;
    double fs[64],cs[64]; const char *as[64]; int q=-1;
    int n=cpln_answers(kb,s,&q,fs,cs,as,64);
    printf("Q %d %d\n",qi,n);
    for(int j=0;j<n&&j<64;j++) printf("A %d %d %.17g %.17g %s\n",qi,j,fs[j],cs[j],as[j]?as[j]:"(null)");
  }
  free(line); fclose(m); return 0; }
