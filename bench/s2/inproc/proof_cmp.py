import sys
def tok(s):
    return s.replace('(',' ( ').replace(')',' ) ').split()
def parse(ts):
    t=ts.pop(0)
    if t=='(':
        l=[]
        while ts[0]!=')': l.append(parse(ts))
        ts.pop(0); return l
    return t
def show(x): return x if isinstance(x,str) else '('+' '.join(show(y) for y in x)+')'
def canon(x):
    if isinstance(x,str): return x
    x=[canon(y) for y in x]
    if x and x[0]=='merge/revision': x=[x[0]]+sorted(x[1:],key=show)
    return x
def C(s): return show(canon(parse(tok(s))))
if __name__=='__main__':
    a,b=open(sys.argv[1]).read(),open(sys.argv[2]).read()
    ca,cb=C(a),C(b); print('EQ' if ca==cb else 'DIFF'); 
    if ca!=cb: print('A',ca[:300]); print('B',cb[:300])
