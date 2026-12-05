# w2 Q1/Q4 both values: chainer as-searched (default 1/NA prior on the node the search had not refined) vs settled (concept prior everywhere).
# Run from /hive/protomega/work/pln-s1 with PYTHONPATH=wt/bench/s1/kernel.
import re,sys,io,contextlib
buf=io.StringIO()
with contextlib.redirect_stdout(buf):
    import importlib.util; spec=importlib.util.spec_from_file_location('ps',sys.argv[1]); ps=importlib.util.module_from_spec(spec); spec.loader.exec_module(ps)
p=ps.p
def run(qi,M):
    e,X=ps.Q[qi]; P=next(ps.paths(e,X,{e})); a=(1.0,1.0)
    for n,x,y,s,c in P: a=p.MPany(a,p.ImplCTV(ps.prior(M.get(x,'concept'),x),ps.prior(M.get(y,'concept'),y),(s,c)))
    return a
N=r'([-0-9.eE]+)'
for qi,node in ((1,'c_soil'),(4,'c_promoted')):
    ref=tuple(map(float,re.findall(r'\(STV '+N+' '+N+r'\)',ps.R[qi])[-1]))
    srch=run(qi,{node:'default'}); sett=run(qi,{})
    print('Q%d %s->%s chainer=%r'%(qi,ps.Q[qi][0],ps.Q[qi][1],ref))
    print('   as-searched (default 1/64 on %s) = %r  %s'%(node,srch,'EXACT' if srch==ref else 'd=%.3g'%(abs(srch[0]-ref[0])+abs(srch[1]-ref[1]))))
    print('   settled (concept prior everywhere) = %r  ds=%.3g dc=%.3g'%(sett,sett[0]-ref[0],sett[1]-ref[1]))
