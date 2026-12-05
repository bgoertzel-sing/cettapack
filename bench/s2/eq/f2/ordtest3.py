exec(open('ordtest.py').read().split('want={')[0])
want={'FastProbePaysOff':0.29387755106459684,'CheapProbePaysOff':0.6153061224858335,'LocalProbePaysOff':0.2295918367727533}
done=set()
for t,items,der in CAP:
    if t[0] not in want or t[0] in done or want[t[0]] is None: continue
    done.add(t[0])
    G=lambda L:sorted(L,key=lambda x:-x[1])
    for nm,D in (('grp',G(der)),)+(('src',der),('rev',der[::-1])):
        for k in range(len(D)+1):
            seq=D[:k]+items+D[k:]; ws=cs=0.0
            for _,s,c in seq: ws+=s*c; cs+=c
            print(t[0],nm,'fact@',k,ws/cs==want[t[0]], repr(ws/cs))
