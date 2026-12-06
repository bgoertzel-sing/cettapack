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
/* tracked allocation (p2c): with cpx_track set, blocks are linked into one list and cpx_xrelease() frees them all
   (the exporter's per-export state, including what a refusal unwinds past); with cpx_track clear they are plain
   malloc/realloc/free. A block must be freed or reallocated in the mode it was allocated in. */
extern int cpx_track;
/* memory budget (p2c): with cpx_xlimit > 0, when live tracked bytes + the term store exceed it, cpx_xoom() is called
   once (it is cleared first; the exporter's handler longjmps out of the export) */
extern size_t cpx_xlimit; extern void (*cpx_xoom)(void);
void *cpx_xmalloc(size_t n);
void *cpx_xrealloc(void *p, size_t n);
void cpx_xfree(void *p);
void cpx_xrelease(void);
/* growable string buffer (allocated with cpx_x*: an exporter-internal Buf is tracked, a caller's Buf is not) */
typedef struct { char *p; size_t n, cap; } Buf;
void buf_put(Buf *b, const char *s, size_t n);
void buf_puts(Buf *b, const char *s);
void buf_free(Buf *b);
void cpx_S(Buf *b, T t);                      /* Python S(): (a b (c)) */
/* parse program text: top-level forms (lists only, as export_kb3 `top`) */
int cpx_parse(const char *text, T **forms);   /* returns count; *forms malloc'd */
#endif
