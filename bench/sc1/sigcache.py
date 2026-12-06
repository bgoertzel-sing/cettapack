#!/usr/bin/env python3
"""sc-p1 Do 1: binding-time signature + on-disk export cache for the PLN-kernel pack.
static  = ordered non-query top-level forms of the example (compileadd atoms+TVs, rules,
          base rates, priors, ...) with each query replaced by a position marker (queries
          snapshot the KB where they stand), + exporter source, kernel build, TV-formula lib, deny list.
dynamic = the query forms. Today's exporter also writes Q lines, so the cache entry key is
          <static sig>-<dynamic hash>; the static sig alone names the family.
Usage: sigcache.py EXAMPLE --cache DIR --exporter PY --kernel FILE [--tvlib F] [--deny F] [--sig-only]
Prints: HIT|MISS <key> <dag> <map> <ms>   (or the signature JSON with --sig-only)"""
import sys, os, re, json, hashlib, subprocess, time, argparse, tempfile, shutil
def tok(s): s=re.sub(r';[^\n]*','',s); return re.findall(r'\(|\)|[^\s()]+',s)
def parse(ts):
    out=[];st=[out]
    for t in ts:
        if t=='(': n=[]; st[-1].append(n); st.append(n)
        elif t==')': st.pop()
        else: st[-1].append(t)
    return out
def S(x): return '('+' '.join(S(y) for y in x)+')' if isinstance(x,list) else x
def is_query(f):
    if not f: return False
    if f[0]=='query': return True
    if f[0]=='collapse' and len(f)>1 and isinstance(f[1],list) and f[1][:1]==['query']: return True
    if f[0]=='test' and len(f)>1 and isinstance(f[1],list) and f[1][:1] in (['query'],['collapse']): return True
    return False
def qkb(f):
    # p2c: a (test (collapse X) ..) whose X is not a query (test_explicit_exists) made this walk index into a string and
    # crash the router's key step; it now stops at a non-list (unchanged result wherever it did not crash)
    q=f
    while isinstance(q,list) and q and q[0]!='query': q=q[1] if len(q)>1 else None
    return q[2] if isinstance(q,list) and len(q)>2 else '?'
def H(b): return hashlib.sha256(b).hexdigest()
def fileh(p): return H(open(p,'rb').read()) if p else H(b'')
def dirh(d):
    # chainer build (v3, for replayed static output): sha over the sorted .metta files of the image dir and lib/
    if not d: return None
    fs=sorted(os.path.relpath(os.path.join(r,f),d) for r,_,ns in os.walk(d) for f in ns
              if f.endswith('.metta') and (r==d or os.path.relpath(r,d).split(os.sep)[0]=='lib'))
    return H('\n'.join('%s %s'%(f,fileh(os.path.join(d,f))) for f in fs).encode())
def signature(example, exporter, kernel, tvlib=None, deny=None, chainer=None):
    top=[f for f in parse(tok(open(example).read())) if isinstance(f,list)]
    st=[]; dy=[]
    for f in top:
        if is_query(f): st.append('QUERY@'+S(qkb(f)) if isinstance(qkb(f),list) else 'QUERY@'+qkb(f)); dy.append(S(f))
        else: st.append(S(f))
    comp={'kb':H('\n'.join(st).encode()),'exporter':fileh(exporter),'kernel':fileh(kernel),
          'tvlib':fileh(tvlib),'deny':fileh(deny)}
    if chainer: comp['chainer']=dirh(chainer)
    sig=H(json.dumps(comp,sort_keys=True).encode())
    return {'sig':sig,'dyn':H('\n'.join(dy).encode()),'components':comp,'n_static':len(st),'n_query':len(dy)}
def get_or_build(example, cache, exporter, kernel, tvlib=None, deny=None, timeout=300, chainer=None):
    t0=time.time(); s=signature(example,exporter,kernel,tvlib,deny,chainer)
    key=s['sig'][:32]+'-'+s['dyn'][:16]; d=os.path.join(cache,key)
    dag,mp=os.path.join(d,'kb.dag'),os.path.join(d,'kb.map')
    if os.path.exists(os.path.join(d,'manifest.json')):
        return 'HIT',key,dag,mp,(time.time()-t0)*1000
    os.makedirs(cache,exist_ok=True); tmp=tempfile.mkdtemp(prefix='.build-',dir=cache)
    te=time.time()
    with open(os.path.join(tmp,'kb.dag'),'w') as o:
        r=subprocess.run([sys.executable,exporter,example,os.path.join(tmp,'kb.map')],stdout=o,stderr=subprocess.PIPE,timeout=timeout)
    if r.returncode: shutil.rmtree(tmp,ignore_errors=True); raise RuntimeError('export failed rc=%d %s'%(r.returncode,r.stderr[-300:]))
    s.update(example=os.path.abspath(example),export_ms=(time.time()-te)*1000,built=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))
    json.dump(s,open(os.path.join(tmp,'manifest.json'),'w'),indent=1,sort_keys=True)
    try: os.rename(tmp,d)
    except OSError: shutil.rmtree(tmp,ignore_errors=True)   # lost a race: other writer's entry is identical by key
    return 'MISS',key,dag,mp,(time.time()-t0)*1000
if __name__=='__main__':
    a=argparse.ArgumentParser(); a.add_argument('example'); a.add_argument('--cache',default='cache/sc1')
    a.add_argument('--exporter',required=True); a.add_argument('--kernel',required=True)
    a.add_argument('--tvlib'); a.add_argument('--deny'); a.add_argument('--chainer',help='image dir: hash its .metta + lib/*.metta into the key (needed when replayed static output is cached)')
    a.add_argument('--sig-only',action='store_true'); o=a.parse_args()
    if o.sig_only: print(json.dumps(signature(o.example,o.exporter,o.kernel,o.tvlib,o.deny,o.chainer),sort_keys=True)); sys.exit(0)
    st,key,dag,mp,ms=get_or_build(o.example,o.cache,o.exporter,o.kernel,o.tvlib,o.deny,chainer=o.chainer)
    print(st,key,dag,mp,'%.1f'%ms)
