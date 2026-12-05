import sys
O='/hive/protomega/work/pln-s2/tmp/t3p'; O4='/hive/protomega/work/pln-s2/tmp/t4'
for n in sys.argv[1:]:
    c=[l.rstrip('\n') for l in open('%s/%s.chainer.r1.out'%(O,n),errors='replace') if l.startswith('(: (by') or l.startswith('(: (merge') or l.startswith('is (:')]
    k=open('%s/%s.kern4.out'%(O4,n),errors='replace').read()
    k3=open('%s/%s.kern.r1.out'%(O,n),errors='replace').read()
    miss=[x for x in c if x.replace('is ','',1).split(' should')[0] not in k]
    miss3=[x for x in c if x.replace('is ','',1).split(' should')[0] not in k3]
    nat=k.count('(route native'); ch=k.count('(route chainer')
    print(n,'chainer_answers',len(c),'missing_s2t4',len(miss),'missing_s2t3',len(miss3),'route native',nat,'chainer',ch)
    for x in miss[:2]: print('  MISS',x[:140])
