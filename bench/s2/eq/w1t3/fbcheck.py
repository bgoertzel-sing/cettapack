import sys
def items(s):
    # split top-level (: ...) forms inside a payload string
    out=[];d=0;st=None
    for i,ch in enumerate(s):
        if ch=='(':
            if d==1 and s.startswith('(:',i): st=i
            d+=1
        elif ch==')':
            d-=1
            if d==1 and st is not None: out.append(s[st:i+1]); st=None
    return out
tot=ok=0
for n in open('tmp/k3/w1.names').read().split():
    plain=open('tmp/t3/plain/%s.out'%n,errors='replace').read()
    for l in open('tmp/s2t3/%s.out'%n,errors='replace'):
        if not l.startswith('(route chainer'): continue
        p=l.strip()[len('(route chainer '):-1]
        its=items(p) or [p]
        for it in its:
            tot+=1; f=it in plain; ok+=f
            print(n,'FOUND' if f else 'MISSING',it[:110])
print('fallback items',tot,'found_in_plain',ok)
