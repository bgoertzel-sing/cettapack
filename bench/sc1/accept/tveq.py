#!/usr/bin/env python3
"""sc-p1 acceptance 1 (TV-EQ of native answers, proofs ignored).
mk:    tveq.py mk ROUTED.metta OUT.metta  -> every !(test X Y) whose X contains pln-qi becomes
       !(tvcmp K (collapse X) (collapse Y)); a failing compare does not abort the run (unlike test)
check: tveq.py check STDOUT               -> per K: multiset of (statement, TV) of every (: proof stmt tv)
       in the kernel result vs the expected value written in the program (= the chainer's, which passes)
Prints one line per compare and 'TVEQ n/m'."""
import sys, re
def tops(s):
    out = []; i = 0; n = len(s)
    while i < n:
        c = s[i]
        if c == ';':
            j = s.find('\n', i); i = n if j < 0 else j; continue
        if c in '!(':
            st = i; k = i + 1 if c == '!' else i; d = 0
            while k < n:
                ch = s[k]
                if ch == '"':
                    k += 1
                    while k < n and s[k] != '"': k += 2 if s[k] == '\\' else 1
                elif ch == '(': d += 1
                elif ch == ')':
                    d -= 1
                    if d == 0: break
                k += 1
            out.append(s[st:k + 1]); i = k + 1; continue
        i += 1
    return out
def tok(s): return re.findall(r'"(?:\\.|[^"])*"|\(|\)|[^\s()]+', s)
def parse(ts):
    out = []; st = [out]
    for t in ts:
        if t == '(': n = []; st[-1].append(n); st.append(n)
        elif t == ')': st.pop()
        else: st[-1].append(t)
    return out
def S(x): return '(' + ' '.join(S(y) for y in x) + ')' if isinstance(x, list) else x
def alpha(x, m):
    # rename variables in order of first appearance ($V0 vs $V1 are the same statement)
    if isinstance(x, list): return [alpha(y, m) for y in x]
    if x.startswith('$'): return m.setdefault(x, '$_%d' % len(m))
    return x
def anns(x, acc):
    if isinstance(x, list):
        if len(x) == 4 and x[0] == ':' and isinstance(x[3], list) and x[3][:1] in (['STV'], ['CTV']):
            acc.append((S(alpha(x[2], {})), S(x[3]))); return acc
        for y in x: anns(y, acc)
    return acc
if sys.argv[1] == 'mk':
    src = open(sys.argv[2]).read(); out = []; k = 0
    for f in tops(src):
        if f.startswith('!(test') and 'pln-qi' in f:
            t = parse(tok(f[1:]))[0]
            out.append('!(tvcmp %d (collapse %s) (collapse %s))' % (k, S(t[1]), S(t[2]))); k += 1
        else: out.append(f)
    out.append('!(tvroutes (collapse (match &self (pln-fell-back $k $s) ($k $s))))')
    # p1a review 3 item 5: pln-partial (native prefix confirmed, rest from the chainer) and pln-stream-refused
    # (native prefix disagreed, chainer stream used) are fallbacks too
    out.append('!(tvpartial (collapse (match &self (pln-partial $k $s $n $m) ($k $s $n $m))))')
    out.append('!(tvrefused (collapse (match &self (pln-stream-refused $k $s $n $m) ($k $s $n $m))))')
    open(sys.argv[3], 'w').write('\n'.join(out) + '\n'); print('tvcmp', k)
else:
    ok = n = dup = 0
    for l in open(sys.argv[2]):
        if not l.startswith('(tvcmp '): continue
        t = parse(tok(l))[0]; a = sorted(anns(t[2], [])); b = sorted(anns(t[3], [])); n += 1
        raw = not a and not b  # no (: proof stmt TV) in either side (e.g. a numeric probability): compare the values
        if raw: a = [S(alpha(t[2], {}))]; b = [S(alpha(t[3], {}))]
        eq = a == b and len(a) > 0; seteq = (not eq) and len(a) > 0 and set(a) == set(b); ok += eq; dup += seteq
        print('tvcmp %s %s kernel=%d expected=%d' % (t[1], ('RAW-EQ' if raw else 'TV-EQ') if eq else 'TV-EQ-SET(dup)' if seteq else 'DIFF', len(a), len(b)))
        if not eq: print('  kernel  ', a[:4]); print('  expected', b[:4])
    fb = [l.strip() for l in open(sys.argv[2]) if l.startswith('(tvroutes ')]
    def lst(tag):
        x = [l.strip() for l in open(sys.argv[2]) if l.startswith('(%s ' % tag)]
        return x[0][len(tag) + 2:-1] if x else '?'
    print('TVEQ %d/%d' % (ok, n), 'set-eq-with-dups %d' % dup, 'fallbacks:', fb[0][len('(tvroutes '):-1] if fb else '?',
          'partial:', lst('tvpartial'), 'stream-refused:', lst('tvrefused'))
