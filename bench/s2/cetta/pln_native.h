/* pln_native.h: in-process API over the S1 pln_kernel3 op-DAG evaluator (export_kb3.py .dag format). */
#ifndef PLN_NATIVE_H
#define PLN_NATIVE_H
#include <stdio.h>
int  pln_native_load(FILE *f);      /* >=0: number of Q entries; <0: parse error (state freed) */
int  pln_native_query(int qi, int j, double *s, double *c); /* 1 ok, 0 no such Q/answer, -1 empty, -4 bad node */
int  pln_native_nanswers(int qi);    /* answers listed for Q qi (0 = none / not in scope) */
void pln_native_free(void);
#endif
