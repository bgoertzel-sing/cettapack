/* cettapack_export.h: in-process PLN kernel export (cettapack sc-p1, patch 0014). */
#ifndef CETTAPACK_EXPORT_H
#define CETTAPACK_EXPORT_H
#include <stddef.h>
/* Export program text to (dag, map, stderr-lines) text; buffers are malloc'd. Returns DAG node count. */
int cettapack_export_text(const char *text, char **dag, size_t *dn, char **map, size_t *mn, char **err, size_t *en);
/* Signature + cache (review 1: full replay key). Options: kernel = cetta binary, chainer = PeTTaChainer image dir,
   tvlib, deny = files, replay = routed file to check against the entry's stored sha, memo = stat-keyed id memo dir;
   any may be NULL. key_out (>=64), dag_out/map_out (>=4200) get the cache entry paths.
   Returns 0 = hit (replay valid if given), 1 = miss (exported in-process and stored), 2 = hit but replay missing or
   changed, <0 = error. Patch 0014 (cetta) does not call this; its embedded copy predates review 1. */
typedef struct { const char *kernel, *chainer, *tvlib, *deny, *replay, *memo; } CpxOpt;
int cpx_compile(const char *program, const char *cache, const CpxOpt *o, char *key_out,
                char *dag_out, char *map_out, double *ms_sig, double *ms_export);
#endif
