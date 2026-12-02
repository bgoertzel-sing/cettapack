import re
P=r'\(STV ([-0-9.eE]+) ([-0-9.eE]+)\)'
L=[l for l in open('out/w4_pilot/s1_w4.r1.stdout',errors='replace')]
print('stdout lines',len(L)); 
for i,l in enumerate(L[:3]): print('HEAD',i,l[:160].rstrip())
a=[tuple(map(float,re.findall(P,l)[-1])) for l in L if l.startswith('((:') and re.findall(P,l)]
empt=sum(1 for l in L if l.strip() in ('()','[]'))
k=[tuple(map(float,re.findall(P,l)[-1])) for l in open('kernel/w4.kernel.out') if l.startswith('Q ') and 'STV' in l]
print('chainer answers',len(a),'empty lines',empt,'kernel answers',len(k))
print('bit-exact',sum(x==y for x,y in zip(a,k)))
for i,(x,y) in enumerate(zip(a,k)):
    if x!=y: print('DIFF',i,x,y,abs(x[0]-y[0]),abs(x[1]-y[1]))
print('W4CMP_DONE')
