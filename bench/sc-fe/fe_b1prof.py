#!/usr/bin/env python3
"""sc-fe-followups Do 2: profile fe_rebuild's b1 (memo assembly) step by sub-step, without compiling misses.
usage: fe_b1prof.py PROG MEMO [--evict] [--pack]   -> one JSON line
--pack: the memo.pack layout (fe_rebuild now): one load(), then dict lookups; read_ms = the load.
--evict: posix_fadvise(DONTNEED) every memo file first, so b1 reads them cold (what follows a long gate run).
Sub-steps timed separately: key (sha of image id + preamble id + form), exists (stat), read (open+read)."""
import sys, os, json, time, argparse
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.path.insert(0, os.path.join(H, '..', 'sc-inc'))
import fe_rebuild as rb
ap = argparse.ArgumentParser(); ap.add_argument('prog'); ap.add_argument('memo'); ap.add_argument('--evict', action='store_true'); ap.add_argument('--pack', action='store_true'); a = ap.parse_args()
R = {}
t = time.time(); iid = rb.imgid(); R['imgid_ms'] = round((time.time() - t) * 1000)
t = time.time(); pre, ca = rb.split(rb.forms(a.prog)); R['split_ms'] = round((time.time() - t) * 1000)
R['forms'] = len(ca); R['pre_forms'] = len(pre); R['pre_bytes'] = len('\n'.join(pre))
if a.evict:
    t = time.time(); n = 0
    for e in os.scandir(a.memo):
        if e.is_file() and not e.name.startswith('.'):
            fd = os.open(e.path, os.O_RDONLY); os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED); os.close(fd); n += 1
    R['evicted'] = n; R['evict_ms'] = round((time.time() - t) * 1000)
tk = te = tr = 0.0; hit = 0; slow = []
if a.pack:
    t = time.time(); m = rb.load(a.memo); tr = time.time() - t; pid = rb.preid(pre)
    for f in ca:
        t0 = time.time(); k = rb.key(iid, pre, f, pid); t1 = time.time(); v = m.get(k); hit += v is not None; te += time.time() - t1; tk += t1 - t0
    ca = []
for j, f in enumerate(ca):
    t0 = time.time(); k = rb.key(iid, pre, f); t1 = time.time(); kp = os.path.join(a.memo, k); ok = os.path.exists(kp); t2 = time.time()
    if ok: open(kp).read(); hit += 1
    t3 = time.time(); tk += t1 - t0; te += t2 - t1; tr += t3 - t2
    if t3 - t1 > 0.05: slow.append(round((t3 - t1) * 1000))
R.update(hits=hit, key_ms=round(tk * 1000), exists_ms=round(te * 1000), read_ms=round(tr * 1000),
         lookups_over_50ms=len(slow), max_lookup_ms=max(slow) if slow else None, load=open('/proc/loadavg').read().split()[0])
print(json.dumps(R), flush=True)
