# frozen settings from SOL (deadline 240 s, 1 s steps, all states, linear regression, 1.5M rows per block), applied to one coin. Uses 2025-12-01..12 only.
import sys;sys.path.insert(0,'/root/code')
from try4 import *
import json
CO=sys.argv[1];H=240
GR={'imb':(-.95,-.8,-.6,-.4,-.2),'bas60':(-1,-.6,-.4,-.2,0,.2),'sret5':(-3,-1.5,-.5,0)}
def jobc(a):
    d,sd=a;NP=cfg(ALL,OWN);return a,train2(K,NP,n=1500000,H=H,d=d,BL=B2,seed=sd)
if __name__=='__main__':
    K=load(list(range(1,13)),coin=CO,leg='/root/d/fut/');L.fees(f8(1.5),f8(4.5),f8(0.));L.oneleg(C.c_int(1));ok=K['ok'].copy();sn=K['sn'];sp=(sn['ba']-sn['bb'])[ok]
    print(CO,'spread bp %.3f'%(sp.mean()/TICKS[CO]/K['mid'][ok].mean()*1e4),'basis %.2f sd %.2f'%(K['bas'][ok].mean(),K['bas'][ok].std()),flush=True)
    s=starts(K,10,600);day=s//86400;tr=day<10;S=np.concatenate([s,s]);A=np.repeat([1,0],len(s));n=len(s);rt=lambda c:c[:n]+c[n:];cfgd={}
    J=[(d,sd) for sd in(1,2) for d in(500.,900.)]
    K['ok']=ok&(np.arange(K['N'])<10*86400)
    with mp.Pool(2) as P: R=dict(P.map(jobc,J,chunksize=1))
    K['ok']=ok;Y={}
    for d in(500.,900.):
        a=rt(run(0,S,A,H,d)[0]);b=rt(run(1,S,A,H,d)[0]);best=None
        for f,G_ in GR.items():
            for kap in G_:
                L.rule(f8(kap),C.c_int(ZN.index(f)),f8(1e9),C.c_int(0));x=rt(run(2,S,A,H,d)[0])
                if best is None or x[tr].mean()<best[0]: best=(x[tr].mean(),f,kap,x)
        cfgd[str(int(d))]=dict(state=best[1],kappa=best[2]);xr=[]
        for sd in(1,2):
            TH=R[(d,sd)];cfg(ALL,OWN);np.save(f'/root/d/fin_{CO}_{int(d)}_{sd}.npy',TH.mean(0));c,k,m=cross(TH,S,A,H,d);v,kv,mv=evalp(TH.mean(0),S,A,H,d);xr.append(np.where(tr,rt(c),rt(v)))
        r=np.mean(xr,0);Y[int(d)]=(a,b,best[3],r)
        for lab,q in(('train',tr),('val',~tr)): print(CO,int(d),lab,'A %.3f B %.3f C(%s %.2f) %.3f R %.3f'%(a[q].mean(),b[q].mean(),best[1],best[2],best[3][q].mean(),r[q].mean()),'| R-B %.3f (%.3f)'%summ(r[q],b[q],s[q]//3600),'| R-C %.3f (%.3f)'%summ(r[q],best[3][q],s[q]//3600),'seeds',[round(x[q].mean(),3) for x in xr],flush=True)
    json.dump(cfgd,open(f'/root/d/fin_{CO}.json','w'));np.savez(f'/root/d/tv_{CO}.npz',s=s,**{f'{m}{d}':Y[d][i] for d in Y for i,m in enumerate('ABCR')})
