#!/usr/bin/env python3
# brag: is the last XProbePaysOff($V0) commit before each answer the all-children fold?
# children = signal_X (0.9,0.8) + one MP per XGood observation: true -> (0.8, 0.8999999997518513), false -> (0.1, 0.8999999995588468)
# (MP outputs copied from out6/brag.stdout L240/L266). BaseRateAcc: wsum+=s*c, csum+=c; tv=(wsum/csum, csum/(csum+800)).
T=(0.8,0.8999999997518513); F=(0.1,0.8999999995588468)
obs={'Reliable':(9,1),'Cheap':(7,3),'HighVolume':(9,1),'Fast':(2,8),'Local':(1,9),'Fragile':(0,10)}
committed={'Reliable':(0.743877551036603,0.012101753516124815),'Cheap':(0.6153061224858335,0.01210175351565391),
 'HighVolume':(0.743877551036603,0.012101753516124815),'Fast':(0.29387755106459684,0.01210175351447665),
 'Local':(0.2295918367727533,0.012101753514241202),'Fragile':(0.16530612247837756,0.01210175351400575)}
for X,(t,f) in obs.items():
    ch=[(0.9,0.8)]+[T]*t+[F]*f; w=0.0; cs=0.0
    for s,c in ch: w+=s*c; cs+=c
    r=(w/cs,cs/(cs+800)); k=committed[X]
    print(X,'all-children',r,'committed',k,'EXACT' if r==k else 'diff s %.1e c %.1e'%(abs(r[0]-k[0]),abs(r[1]-k[1])))
