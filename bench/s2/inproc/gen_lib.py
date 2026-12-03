import sys,re
E='/hive/protomega/work/pln-s2/tmp/img-s2/examples'; K='/hive/protomega/work/pln-s2/tmp/k3'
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
def sub(s,i):
    d=0;k=i
    while k<len(s):
        if s[k]=='(': d+=1
        elif s[k]==')':
            d-=1
            if d==0: return s[i:k+1]
        k+=1
def queries(f):
    qs=[]
    for m in re.finditer(r'\(query\s+(\d+)\s+(\S+)\s+\(:\s+(\$\S+)\s+',f):
        st=m.end(); depth=0; k=st
        while True:
            c=f[k]
            if c=='(': depth+=1
            elif c==')':
                if depth==0: break
