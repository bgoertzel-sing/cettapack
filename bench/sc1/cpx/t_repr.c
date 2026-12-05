#include "cpx_util.h"
#include <stdio.h>
#include <stdlib.h>
int main(){ char l[128], o[64]; while(fgets(l,sizeof l,stdin)){ double x=strtod(l,NULL); py_repr_double(o,x); puts(o);} return 0; }
