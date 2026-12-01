import statistics as st,sys
D=sys.argv[1]; R=int(sys.argv[2]) if len(sys.argv)>2 else 3
W=['deductionrevision','flyingraven','raveninduction','base_rate_acceptance_game_pettachainer','direct','existential_residual','machine_failure_inversion','raveninduction_implication_pettachainer','smokes','stationops_fold_inverse','toothbrush']
def t(p): return float(open(p).read().split('\n')[-2].split()[0]) if open(p).read().strip() else float('nan')
def w(p): return float([l for l in open(p).read().split('\n') if l.strip()][-1].split()[0])
print('# w1 paired RUNS=%d (vm2, cold processes, wall s, median of RUNS; kernel = export_kb3 + pln_kernel3 eval; build separate)'%R)
print('%-40s %8s %8s %8s %8s %9s'%('example','chainer','export','kernel','k_total','ratio'))
C=[];K=[]
for n in W:
    c=[w('%s/chainer/r%d/%s.time'%(D,r,n)) for r in range(1,R+1)]
    e=[w('%s/kernel/r%d/%s.export.time'%(D,r,n)) for r in range(1,R+1)]
    k=[w('%s/kernel/r%d/%s.kernel.time'%(D,r,n)) for r in range(1,R+1)]
    tot=[a+b for a,b in zip(e,k)]
    C.append(c);K.append(tot)
    mc,mt=st.median(c),st.median(tot)
    print('%-40s %8.2f %8.2f %8.2f %8.2f %8.0fx'%(n,mc,st.median(e),st.median(k),mt,mc/max(mt,0.01)))
b=[w('%s/kernel/r%d/build.time'%(D,r)) for r in range(1,R+1)]
sc=[sum(C[i][r] for i in range(len(W))) for r in range(R)]; sk=[sum(K[i][r] for i in range(len(W))) for r in range(R)]
print('per-round sums chainer',sc,'kernel(export+eval)',[round(x,2) for x in sk],'build',b)
print('suite median: chainer %.2f s, kernel export+eval %.2f s, +build %.2f s -> %.0fx (incl. build)'%(st.median(sc),st.median(sk),st.median(b),st.median(sc)/(st.median(sk)+st.median(b))))
print('note: timer resolution 0.01 s; kernel eval mostly at/below resolution -> ratios per example are lower bounds/indicative only')
