# fee sensitivity on SOL, two legs, 2025-12-01..12 only. The policy is retrained for each futures tier; spot trades at once at the implied quote.
import sys;sys.path.insert(0,'/root/code')
from try4 import *
TI={0:(1.5,4.5),3:(.4,3.0),6:(0.,2.4)};H=240
def job(a):
    t,sd=a;L.oneleg(C.c_int(0));L.spotmode(C.c_int(1),f8(0.01));L.fees(f8(TI[t][0]),f8(TI[t][1]),f8(0.));NP=cfg(ALL,OWN);return a,train2(K,NP,n=1500000,H=H,d=500.,BL=B2,seed=sd)
if __name__=='__main__':
    K=load(list(range(1,13)),leg='/root/d/spot/');ok=K['ok'].copy();K['ok']=ok&(np.arange(K['N'])<10*86400)
    with mp.Pool(2) as P: R=dict(P.map(job,[(0,1),(3,1),(6,1)],chunksize=1))
    K['ok']=ok;L.oneleg(C.c_int(0));L.spotmode(C.c_int(1),f8(0.01));cfg(ALL,OWN);s=starts(K,10,600);day=s//86400;tr=day<10;S=np.concatenate([s,s]);A=np.repeat([1,0],len(s));n=len(s);rt=lambda c:c[:n]+c[n:];T0=R[(0,1)];Z={'s':s}
    for t in TI:
        L.fees(f8(TI[t][0]),f8(TI[t][1]),f8(0.));a=rt(run(0,S,A,H)[0]);b=rt(run(1,S,A,H)[0]);TH=R[(t,1)];np.save(f'/root/d/tier{t}.npy',TH);o={}
        for nm,th in(('R retrained',TH),('R from tier 0',T0)):
            c,k,m=cross(th,S,A,H);v,_,mv=evalp(th.mean(0),S,A,H);o[nm]=np.where(tr,rt(c),rt(v));q2=np.r_[tr,tr];ms=m[q2].mean()
            for lab,q in(('train',tr),('val',~tr)): print('futures tier',t,TI[t],nm,lab,'without spot fee: A %.2f B %.2f R %.2f'%(a[q].mean(),b[q].mean(),o[nm][q].mean()),'R-B %.3f (%.3f)'%summ(o[nm][q],b[q],s[q]//3600),'maker share %.3f'%ms,flush=True)
        Z[f'A{t}'],Z[f'B{t}'],Z[f'R{t}']=a,b,o['R retrained']
    np.savez('/root/d/feetier.npz',**Z)
