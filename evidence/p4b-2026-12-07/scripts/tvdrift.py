# p4b: per w2 query, each distinct chainer proof text and the TVs it was printed with at each budget
import re,glob,collections,hashlib
by=collections.defaultdict(list)
for f in sorted(glob.glob('chain/q*_b*.out')):
    m=re.search(r'q(\d+)_b(\d+)',f); q,b=int(m.group(1)),int(m.group(2))
    ls=[l for l in open(f) if l.startswith('(')]
    if not ls or ls[-1].strip()=='()': continue
    l=ls[-1].strip()
    m2=re.match(r'^\(\(: (.*) (\(Inheritance [^)]*\)) \(STV ([^ ]+) ([^)]+)\)\)\)$',l)
    if not m2: print('unparsed',f); continue
    by[(q,m2.group(1))].append((b,m2.group(3),m2.group(4)))
print('q\tproof_sha256_12\tbudgets\tdistinct_TVs\tTV per budget')
for (q,p),v in sorted(by.items()):
    tvs=set((s,c) for b,s,c in v)
    print('%d\t%s\t%s\t%d\t%s'%(q,hashlib.sha256(p.encode()).hexdigest()[:12],','.join(str(b) for b,_,_ in sorted(v)),len(tvs),' | '.join('b%d %s/%s'%(b,s,c) for b,s,c in sorted(v))))
