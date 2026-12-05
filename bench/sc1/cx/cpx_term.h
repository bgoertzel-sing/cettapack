/* cpx_term.h: hash-consed terms for the in-process exporter (sc-p1 Do 2b). */
#ifndef CPX_TERM_H
#define CPX_TERM_H
#include <stddef.h>
typedef int T;                 /* term id; -1 = none */
void cpx_term_reset(void);
T cpx_sym(const char *s, size_t n);           /* intern symbol */
T cpx_tup(const T *xs, int n);                /* intern tuple */
int cpx_is_tup(T t);
int cpx_len(T t);                             /* tuple arity (0 for symbols) */
T cpx_at(T t, int i);                         /* i-th child */
const char *cpx_name(T t);                    /* symbol text (NULL for tuples) */
int cpx_isv(T t);                             /* symbol starting with '$' */
int cpx_hasv(T t);
/* growable string buffer */
typedef struct { char *p; size_t n, cap; } Buf;
void buf_put(Buf *b, const char *s, size_t n);
void buf_puts(Buf *b, const char *s);
void buf_free(Buf *b);
void cpx_S(Buf *b, T t);                      /* Python S(): (a b (c)) */
/* parse program text: top-level forms (lists only, as export_kb3 `top`) */
int cpx_parse(const char *text, T **forms);   /* returns count; *forms malloc'd */
#endif
