/* pln_native_test DAG: prints the CLI's Q line format via the in-process API (diff vs pln_kernel3 DAG). */
#include <stdio.h>
#include "pln_native.h"
int main(int argc,char**argv){ FILE*f=argc>1?fopen(argv[1],"r"):stdin; if(!f){perror("open");return 2;}
  int n=pln_native_load(f); if(n<0){ fprintf(stderr,"load %d\n",n); return 3; }
  for(int qi=0;qi<n;qi++){ int k=pln_native_nanswers(qi); if(!k){ printf("Q %d none\n",qi); continue; }
    for(int j=0;j<k;j++){ double s,c; int r=pln_native_query(qi,j,&s,&c);
      if(r==1) printf("Q %d %.17g %.17g\n",qi,s,c); else printf("Q %d rc=%d\n",qi,r); } }
  pln_native_free(); return 0; }
