import sys
sys.argv=['x','dummy']
exec(open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'../../inproc/gen_lib.py')).read())
E='/hive/protomega/work/pln-s2/tmp/img-s2/examples'
for n in open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'../../inproc/w1.names')).read().split()+['s0_w2_wmtm','s0_w3_benchgen']:
    fs=tops(open('%s/%s.metta'%(E,n)).read())
    qi=[i for i,f in enumerate(fs) if f.startswith('!') and '(query ' in f]
    if not qi: print(n,'queries 0'); continue
    after=[f for i,f in enumerate(fs) if i>qi[0] and not (f.startswith('!') and '(query ' in f)]
    print(n,'queries',len(qi),'nonquery_after_first_query',len(after),'|',' '.join(a[:50].replace('\n',' ') for a in after[:2]))
