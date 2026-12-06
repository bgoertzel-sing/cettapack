#!/usr/bin/env python3
"""sc-p1 Do 3: lazy KB ingest wrapper.
usage: gen_lazy.py EXAMPLE DAG MAP PROTO2_OUT OUT_PREFIX
writes OUT_PREFIX.eager.metta (S2 ordfix in-place wrapper: every compileadd runs where it stands)
and    OUT_PREFIX.lazy.metta  (compileadds deferred into sidecar groups OUT_PREFIX.g<i>.metta, one group
       per run of compileadds between two queries; a query first asks the kernel and, only if the kernel
       has no answer, imports the groups that precede it and are not yet imported, then runs the chainer).
Native answers come from the per-query snapshot map (<kb>@q<N>), so the kernel never depends on chainer
ingest; the chainer sees exactly the compileadds that precede the query, as in the plain program."""
import sys, os, re, json
HERE=os.path.dirname(os.path.abspath(__file__))
# p2c (t-2026-12-06-cettapack-sc-p2c-live): (1) a statement inside a quoted proof-fact string is escaped (a string
# literal such as "Rex" made the replay file unreadable); (2) an open query is no longer always kept on the chainer:
# the capture run records the in-process kernel's answers next to the chainer's (pln-capq), and mk_replay.py serves
# the query natively only if the bound atoms are equal, in order. CETTAPACK_P2C=0 restores main 1217669's output.
P2C=os.environ.get('CETTAPACK_P2C','1')!='0'
def qs_(s): return s.replace('\\','\\\\').replace('"','\\"') if P2C else s
sys.path.insert(0, os.path.join(HERE,'..','..','s2','eq','timing'))
ex,dag,mp,p2o,outp=sys.argv[1:6]
src=open(ex).read()
# top-level form splitter and query extractor, same as S2 gen_t3b_wrap.py / ordfix gen_t3_wrap_ord.py
def tops(s):
    out=[];i=0;n=len(s)
    while i<n:
        if s[i]==';':
            j=s.find('\n',i); j=n if j<0 else j; i=j; continue
        if s[i]=='!' or s[i]=='(':
            st=i; k=i+1 if s[i]=='!' else i; d=0
            while k<n:
                c=s[k]
                if c=='"':
                    k+=1
                    while k<n and s[k]!='"': k+= 2 if s[k]=='\\' else 1
                elif c=='(': d+=1
                elif c==')':
                    d-=1
                    if d==0: break
                k+=1
            out.append(s[st:k+1]); i=k+1; continue
        i+=1
    return out
def queries(f):
    qs=[]
    for m in re.finditer(r'\(query\s+(\d+)\s+(\S+)\s+\(:\s+(\$\S+)\s+',f):
        st=m.end(); depth=0; k=st
        while True:
            c=f[k]
            if c=='(': depth+=1
            elif c==')':
                if depth==0: break
                depth-=1
            elif c.isspace() and depth==0: break
            k+=1
        qs.append((m.group(1),m.group(2),f[st:k]))
    return qs
# proofs (p2m_t3b.py logic, no deny list)
def term_end(s,i):
    if s[i]=='(':
        d=0
        for k in range(i,len(s)):
            if s[k]=='(': d+=1
            elif s[k]==')':
                d-=1
                if d==0: return k+1
        return len(s)
    k=i
    while k<len(s) and s[k] not in ' ()': k+=1
    return k
def cv(s):
    ids={}
    def f(m):
        v=m.group(0); ids.setdefault(v,len(ids)); return '$V%d'%ids[v]
    return re.sub(r'\$[A-Za-z0-9_]+',f,s)
PA=[]; PQ=[]
for l in open(p2o):
    l=l.rstrip('\n')
    if not l.startswith('Q '): continue
    r=l.split(' ',2)[2]; e=term_end(r,0); PA.append((r[:e],r[e:].strip())); PQ.append(int(l.split()[1]))
QI={int(l.split()[1]):l.split()[2] for l in open(mp) if l.startswith('Q ') and len(l.split())>2}
MK=set(QI.values())
snap=any('@q' in v for v in QI.values())
if snap:
    PF=['(pln-proof-k %s "%s" %s %s)'%(QI[qi],qs_(cv(b)),b,p) for qi,(b,p) in zip(PQ,PA)]
else:
    # v3.2 (review 2): proof facts are keyed by KB even without snapshots. Keyed by statement only, a
    # file with two KBs proving the same statement got both KBs' proofs (machine_failure_inversion).
    seen=set(); PF=[]
    for qi,(b,p) in zip(PQ,PA):
        k=QI.get(qi)
        if k is None or (k,b,p) in seen: continue
        seen.add((k,b,p)); PF.append('(pln-proof-k %s "%s" %s %s)'%(k,qs_(cv(b)),b,p))
# deny list (S2 bench/s2/inproc/search_dep*.txt, lines '<example> <statement>'): statements with
# search-dependent base rates are never answered natively; their proof facts are dropped, so the native join
# returns nothing and the query falls back (as in S2 ordfix gen_t3_wrap_ord.py).
NAME=os.path.basename(ex)[:-len('.metta')] if ex.endswith('.metta') else os.path.basename(ex)
DEN=set()
for df in ('search_dep.txt','search_dep_s2.txt'):
    fp=os.path.join(HERE,'..','..','s2','inproc',df)
    if os.path.exists(fp):
        DEN|=set(l.split(' ',1)[1].strip() for l in open(fp) if l.startswith(NAME+' '))
# fixture hook (v3.2 Do 4 test): extra denied statements, one per line, from $GEN_LAZY_DENY
if os.environ.get('GEN_LAZY_DENY'):
    DEN|=set(l.strip() for l in open(os.environ['GEN_LAZY_DENY']) if l.strip())
def denied(line):
    return any(line.startswith('(pln-proof "%s"'%qs_(d)) or re.match(r'\(pln-proof-k \S+ "%s"'%re.escape(qs_(d)),line) for d in DEN)
nPF=len(PF); PF=[l for l in PF if not denied(l)]
if P2C:
    # p2c: a proof fact is keyed by the exporter's KB name; a compound KB name (the exporter prints it as a Python tuple,
    # "('contextualFactsKb', 'LOCAL', 'Nil')@q9") made the fact unreadable, and with it the whole replay file. Such a
    # query has no native proof (it is routed to the chainer, pln-qraw).
    PF=[l for l in PF if re.match(r'^\(pln-proof-k [^\s()"\',]+ "',l)]
print('denied',len(DEN),'proof facts dropped',nPF-len(PF),'kept',len(PF),file=sys.stderr)
W=open(os.path.join(HERE,'..','..','s2','inproc','pln_wrap2.metta')).read().strip()
LZ=open(os.path.join(HERE,'pln_lazy.metta')).read().strip()
pre=['\n'.join(PF),W,LZ,'!(callPredicate (Predicate (cettapack_pln_load "%s" "%s")))'%(os.path.abspath(dag),os.path.abspath(mp))]
def is_cadd(f): return f.startswith('!(compileadd ')
eager=[];lazy=[];loaded=False;nq=0;g=0;cur=[];groups=[]
def flush():
    global cur
    if cur:
        # v3 fix: a nested import! of top-level !(compileadd ...) directives leaves the chainer KB empty
        # (forced fallback returned ()), while compileadd called from a function body works. So each deferred
        # compileadd becomes a definition (= (pln-deferred G J) (compileadd ...)), run in order on ingest.
        G=len(groups); p=os.path.abspath('%s.g%d.metta'%(outp,G))
        open(p,'w').write(''.join('(= (pln-deferred %d %d) %s)\n'%(G,j,c[1:]) for j,c in enumerate(cur)))
        groups.append((p,len(cur))); cur=[]
for f in tops(src):
    if f.startswith('!') and '(query ' in f:
        if not loaded: eager.extend(pre); lazy.extend(pre); loaded=True
        flush()
        for N,kb,st in queries(f):
            nk='%s@q%d'%(kb,nq)
            if nk not in MK: nk=kb
            eager.append('!(pln-query-k %s %s %s %s)'%(N,nk,kb,st))
            ps=' '.join('("%s" %d)'%(p,n) for p,n in groups)
            lazy.append('!(pln-query-lazy-k %s %s %s %s (%s))'%(N,nk,kb,st,ps))
            nq+=1
    else:
        eager.append(f)
        if is_cadd(f): cur.append(f)
        else: lazy.append(f)
flush()
open(outp+'.eager.metta','w').write('\n'.join(eager)+'\n')
open(outp+'.lazy.metta','w').write('\n'.join(lazy)+'\n')

# sc-p1 v3: print-faithful routed file (PREFIX.route.metta) for the whole-file gate. Every directive stays as
# written; only each (query N KB PAT) subterm is replaced in place by (pln-qi N KB NK PAT STMT GROUPS), which
# returns the native answers (unified with PAT) or, on fallback, ingests the preceding groups and runs the
# original (query N KB PAT). The kernel is loaded lazily on the first query, so no extra printed line.
# Deferred compileadd directives are listed in PREFIX.route.static (their printed results are what the gate
# still needs; see RESULTS.md).
route=[];rgroups=[];rcur=[];rloaded=False;rq=0;tmpl=[];cap=[];J=0;OPENQ=[];NRAW=[0]
NOPEN=[0]
def is_open(st):
    # open = a variable outside every (Implication ..)/(BiImplication ..) subterm. A rule statement's variables are
    # bound by the rule (the query asks for the rule itself, as raveninduction_implication's (Implication (Raven $x)
    # (Black $x))), so it stays closed; (Grandfather $who c) or (FaultProbability pump $p) are open.
    r=st
    while True:
        m=re.search(r'\((?:Bi)?Implication[\s)]',r)
        if not m: return '$' in r
        r=r[:m.start()]+r[term_end(r,m.start()):]
class QM:
    def __init__(s,st,g): s.st=st; s.g=g
    def start(s): return s.st
    def group(s,i): return s.g[i-1]
def qscan(f):
    # p2c: every (query N KB (: PROOF ..)) occurrence, KB and PROOF parsed as terms (a compound KB such as
    # (contextualFactsKb LOCAL Nil), test_implication_premise, did not match the old regex and stayed an unrouted chainer
    # query that never ingested the deferred compileadds)
    for m in re.finditer(r'\(query\s+(\d+)\s+',f):
        # a symbol ends at any whitespace (term_end stops only at ' ', '(' and ')': a KB name followed by a newline,
        # existential_residual, took the newline and lost its @qN snapshot key)
        i=m.end(); e=term_end(f,i) if f[i]=='(' else i+re.match(r'[^\s()]+',f[i:]).end(); kb=f[i:e]; j=e
        while j<len(f) and f[j].isspace(): j+=1
        if not f.startswith('(:',j): continue
        k=j+2
        while k<len(f) and f[k].isspace(): k+=1
        if k>=len(f): continue
        yield QM(m.start(),(m.group(1),kb,f[k:term_end(f,k) if f[k]=='(' else k+re.match(r'[^\s()]*',f[k:]).end()]))
# GEN_LAZY_OPEN=native turns the open-query rule off (sp_fixture.sh tests the partial-stream rule on an open query)
OPENRULE=os.environ.get('GEN_LAZY_OPEN','chainer')!='native'
# p2c closed-query check (default on with CETTAPACK_P2C; CETTAPACK_P2C_CLOSEDQ=0 turns it off)
CLOSEDQ=P2C and os.environ.get('CETTAPACK_P2C_CLOSEDQ','1')!='0'; CLOSEDQ_L=[]
# A (query ...) outside a !-directive (e.g. inside a definition, base_rate_acceptance_game's accepted?) is not
# rewritten and needs the chainer KB whenever it runs. Then the routed file keeps every compileadd in place
# (no deferral, no replay); only the directive queries are answered in place.
DEFQ=any((not f.startswith('!')) and '(query ' in f for f in tops(src))
print('query in a definition: %s (compileadds kept in place)'%DEFQ if DEFQ else 'query in a definition: no',file=sys.stderr)
def rflush():
    global rcur
    if rcur:
        G=len(rgroups); p=os.path.abspath('%s.g%d.metta'%(outp,G))
        rgroups.append((p,len(rcur))); rcur=[]
for f in tops(src):
    if f.startswith('!') and '(query ' in f:
        if not rloaded:
            hd=[pre[0],W,LZ,'(= (pln-load-args) ("%s" "%s"))'%(os.path.abspath(dag),os.path.abspath(mp))]
            route.extend(hd); tmpl.extend(hd); rloaded=True
        rflush()
        out=[];outc=[];last=0;outx=[];capx=[];lastc=0
        for m in (re.finditer(r'\(query\s+(\d+)\s+(\S+)\s+\(:\s+(\$\S+)\s+',f) if not P2C else qscan(f)):
            e=term_end(f,m.start()); N,kb=m.group(1),m.group(2)
            if P2C and (not m.group(3).startswith('$') or kb.startswith('(')):
                # p2c: a query whose proof term is a constant ((: prf (Count C $x) $tv), test.metta#37) is not answered here
                # (queries() only takes a variable proof), but it needs the chainer KB: before p2c an earlier open query's
                # fallback had ingested the deferred compileadds by then; now they may all be served natively. pln-qraw
                # ingests the groups before it and runs the query on the chainer. It counts as a query snapshot (rq).
                pat=f[m.start():e]; pat=pat[pat.index('(:'):pat.rindex(')')].strip(); rq+=1; NRAW[0]+=1
                ps=' '.join('("%s" %d)'%(p,n) for p,n in rgroups)
                for o_ in (out,outx): o_.append(f[last:m.start()]); o_.append('(pln-qraw %s %s %s (%s))'%(N,kb,pat,ps))
                outc.append(f[last:m.start()]); outc.append(f[m.start():e]); last=e; continue
            st=queries(f[m.start():e])[0][2]
            pat=f[m.start():e]; pat=pat[pat.index('(:'):pat.rindex(')')].strip()
            nk='%s@q%d'%(kb,rq); nk=nk if nk in MK else kb; rq+=1
            ps=' '.join('("%s" %d)'%(p,n) for p,n in rgroups)
            # p2a (iii), p1a review 3 finding 4: an open query (a variable in the statement) stays on the chainer.
            # The kernel can return an incomplete stream for it (SP_RESULTS hnone: 2 of 4 answers).
            if OPENRULE and is_open(st) and P2C and not DEFQ:
                # p2c open-query gate: route.metta keeps pln-qo; the replay template gets a placeholder that mk_replay.py
                # resolves to pln-qi (kernel bound atoms = chainer's, in order, checked on the capture run) or pln-qo
                QX=len(OPENQ)
                OPENQ.append({'qx':QX,'rq':rq-1,'kb':kb,'nk':nk,'stmt':st,
                              'qi':'(pln-qi %s %s %s %s %s (%s))'%(N,kb,nk,pat,st,ps),'qo':'(pln-qo %s %s %s %s (%s))'%(N,kb,pat,st,ps)})
                out.append(f[last:m.start()]); out.append('(pln-qo %s %s %s %s (%s))'%(N,kb,pat,st,ps))
                outx.append(f[last:m.start()]); outx.append('(pln-qx %d)'%QX)
                capx.append(f[lastc:m.start()]); capx.append('(pln-capq %d %s %s (collapse %s))'%(QX,nk,st,f[m.start():e])); lastc=e
                last=e; NOPEN[0]+=1; continue
            if OPENRULE and is_open(st): out.append(f[last:m.start()]); out.append('(pln-qo %s %s %s %s (%s))'%(N,kb,pat,st,ps)); last=e; NOPEN[0]+=1; continue
            out.append(f[last:m.start()]); out.append('(pln-qi %s %s %s %s %s (%s))'%(N,kb,nk,pat,st,ps))
            if CLOSEDQ and not DEFQ:
                # p2c closed-query check: the replay template gets a placeholder that mk_replay.py resolves to pln-qi (the
                # capture's native answers, computed as pln-qi would, equal the chainer's exactly) or to the chainer call
                QX=len(CLOSEDQ_L)
                CLOSEDQ_L.append({'qx':QX,'rq':rq-1,'kb':kb,'nk':nk,'stmt':st,
                                  'qi':'(pln-qi %s %s %s %s %s (%s))'%(N,kb,nk,pat,st,ps),'fb':'(pln-qi-full-fallback %s %s %s %s (%s))'%(N,kb,pat,st,ps)})
                outx.append(f[last:m.start()]); outx.append('(pln-qc %d)'%QX)
                capx.append(f[lastc:m.start()]); capx.append('(pln-capqc %d %s %s %s (collapse %s))'%(QX,nk,st,re.sub(r'\$([A-Za-z0-9_]+)',r'$cqv_\1',pat),f[m.start():e])); lastc=e
                last=e; continue
            outx.append(f[last:m.start()]); outx.append('(pln-qi %s %s %s %s %s (%s))'%(N,kb,nk,pat,st,ps))
            outc.append(f[last:m.start()]); outc.append('(pln-qi %s %s %s %s %s ())'%(N,kb,nk,pat,st)); last=e
        out.append(f[last:]); outc.append(f[last:]); route.append(''.join(out))
        if P2C and capx:
            outx.append(f[last:]); tmpl.append(''.join(outx)); capx.append(f[lastc:]); cap.append(''.join(capx))
        else:
            tmpl.append(route[-1])
            cap.append(f)   # capture = the chainer-only program: queries stay as written
    else:
        if is_cadd(f) and not DEFQ:
            rcur.append(f); tmpl.append('!(pln-replay %d)'%J); cap.append('!(pln-cap %d (collapse %s))'%(J,f[1:])); J+=1
        else: route.append(f); tmpl.append(f); cap.append(f)
rflush()
print('open queries kept on the chainer: %d'%NOPEN[0],file=sys.stderr) if not (P2C and OPENQ) else print('open queries: %d (%d checked against the chainer on capture, rest kept on the chainer)'%(NOPEN[0],len(OPENQ)),file=sys.stderr)
# capture file (cold, also the gate reference): the chainer-only program, except that each static compileadd
# prints its results as one tagged line (cap J (r1 r2 ...)). Expanding every tagged line into its elements
# must give the plain program's stdout byte for byte (checked per workload by run_gate.sh).
if NRAW[0]:
    # the pln-qraw definition goes after the header (pln_lazy.metta has pln-ingest-upto); p2c only
    QR='(= (pln-qraw $steps $kb $pat $ps) (let $_ (pln-ingest-upto 0 $ps) (query $steps $kb $pat)))'
    for L_ in (route,tmpl):
        k_=next(i for i,x in enumerate(L_) if x.startswith('(= (pln-load-args)')); L_.insert(k_+1,QR)
cap.insert(0,'(= (pln-cap $j $rs) (cap $j $rs))')
if P2C and (OPENQ or CLOSEDQ_L):
    # p2c: the capture run loads the in-process kernel (same DAG/map as the replay) and prints, for each open query,
    # one line (capq QX KERNEL-LIST CHAINER-ANSWERS) before returning the chainer's answers unchanged, in order.
    # mk_replay.py removes these lines from the expanded capture and compares the two lists.
    CQ=open(os.path.join(HERE,'pln_capq.metta')).read().strip().replace('@DAG@',os.path.abspath(dag)).replace('@MAP@',os.path.abspath(mp))
    cap.insert(1,CQ)
    if CLOSEDQ_L: cap.insert(1,'\n'.join(PF))   # the replay's proof facts: the closed-query check joins with them
open(outp+'.openq.json','w').write(json.dumps(OPENQ,indent=0)+'\n') if P2C and OPENQ else (os.remove(outp+'.openq.json') if P2C and os.path.exists(outp+'.openq.json') else None)
open(outp+'.closedq.json','w').write(json.dumps(CLOSEDQ_L,indent=0)+'\n') if CLOSEDQ_L else (os.remove(outp+'.closedq.json') if P2C and os.path.exists(outp+'.closedq.json') else None)
tmpl.insert(0,';;REPLAY_DEFS')   # replay directives precede the first query, so their definitions go first
open(outp+'.replay.tmpl','w').write('\n'.join(tmpl)+'\n')
open(outp+'.capture.metta','w').write('\n'.join(cap)+'\n')
assert rq-NRAW[0]==nq, (rq,NRAW[0],nq)
open(outp+'.route.metta','w').write('\n'.join(route)+'\n')
# forced-fallback variants (fixture for the chainer path): no kernel load, so every native lookup is empty
LD=pre[-1]
open(outp+'.eagerfb.metta','w').write('\n'.join(x for x in eager if x!=LD)+'\n')
open(outp+'.lazyfb.metta','w').write('\n'.join(x for x in lazy if x!=LD)+'\n')
print('queries',nq,'groups',len(groups),'deferred',sum(1 for f in tops(src) if is_cadd(f)),'snapshot',snap)
