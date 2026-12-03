P='/hive/protomega/work/pln-s2/'
a=[tuple(map(float,l.split())) for l in open(P+'tmp/t4/w4_inproc_stv.txt') if l.strip()]
k=[tuple(map(float,l.split())) for l in open(P+'wt/bench/s2/eq/w4/kb3_ans.txt') if l.strip()]
r=[tuple(map(float,l.split()[1:])) for l in open('/hive/protomega/work/pln-s1/kernel/w4.ref.out') if l.startswith('T')]
print('n',len(a),len(k),len(r))
print('inproc==kb3',sum(x==y for x,y in zip(a,k)),'of',len(a))
print('inproc==S1ref(T1-T10 repeated)',sum(a[i]==r[i%len(r)] for i in range(len(a))),'of',len(a))
