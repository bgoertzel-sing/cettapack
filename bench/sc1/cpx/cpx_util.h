/* cpx_util.h: small containers for the in-process exporter (sc-p1 Do 2b). */
#ifndef CPX_UTIL_H
#define CPX_UTIL_H
#include "cpx_term.h"
#include <stdint.h>
/* int -> int hash map (keys >= 0), insertion order not kept */
typedef struct { int *k, *v; size_t cap, n; } IMap;
int imap_get(const IMap *m, int key, int dflt);
void imap_put(IMap *m, int key, int val);
void imap_free(IMap *m);
/* ordered set of ints (insertion order, like a dict used as a set) */
typedef struct { int *a; int n, cap; IMap ix; } OSet;
int oset_add(OSet *s, int x);            /* 1 if new */
int oset_has(const OSet *s, int x);
void oset_free(OSet *s);
/* growable int vector */
typedef struct { int *a; int n, cap; } IVec;
void ivec_push(IVec *v, int x);
/* pair key -> int (hash of two ints) */
typedef struct { uint64_t *k; int *v; size_t cap, n; } PMap;
int pmap_get(const PMap *m, int a, int b, int dflt);
void pmap_put(PMap *m, int a, int b, int val);
void pmap_clear(PMap *m);
/* Python repr(float) */
void py_repr_double(char *out, double x);
#endif
