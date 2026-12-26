# execution cost against latency: December 2025, ten days of training then the next five or six days
import sys,ctypes as _c
_C=_c.CDLL;_c.CDLL=lambda n,*a,**k:_C('/root/code/sim_lat.so' if n=='/root/code/sim.so' else n,*a,**k)
sys.path.insert(0,'/root/code')
from roll import *
DL=(200.,500.,900.,1200.,1500.)
def jobl(a):
    d,sd,n=a;NP=cfg(ALL,OWN);return (d,sd),train2(K,NP,n=n,H=H,d=d,BL=B2,seed=sd)
def blk(coin,a,b,n=1500000):
    global K
    import gc
    train,test=list(range(a-10,a)),list(range(a,b+1));K=setup(coin,'dec',train);st=starts(K,20,H+10);rules={d:pick_c(st,d) for d in DL}
    with mp.Pool(2) as P: R=dict(P.imap(jobl,[(d,1,n) for d in DL if d!=500],chunksize=1))
    R[(500.,1)]=np.stack([np.load(f'/root/j/l2/pol_R_{coin}_{a}_1.npy')]*2)
    K=None;KEEP.clear();gc.collect();dt_=[a-1]+test;K=setup(coin,'dec',dt_);dn=np.arange(K['N'])//86400+dt_[0];s=starts(K,60,H+10);s=s[np.isin(dn[s],test)];S=np.concatenate([s,s]);A=np.repeat([1,0],len(s));m=len(s);rt=lambda c:c[:m]+c[m:];o=dict(s=s,day=dn[s],sec=s%86400);cfg(ALL,OWN)
    for d in DL:
        k=int(d);o[f'A{k}']=rt(run(0,S,A,H,d)[0]);o[f'B{k}']=rt(run(1,S,A,H,d)[0]);_,f,kap=rules[d];L.rule(f8(kap),C.c_int(ZN.index(f)),f8(1e9),C.c_int(0));o[f'C{k}']=rt(run(2,S,A,H,d)[0]);o[f'rule{k}']=np.array([ZN.index(f),kap])
        t=R[(d,1)].mean(0);np.save(f'/root/j/lat/pol_{coin}_{a}_{k}.npy',t);c,_,mk=evalp(t,S,A,H,d);o[f'R{k}'],o[f'mR{k}']=rt(c),rt(mk.astype(float));o[f'X{k}']=rt(evalp(R[(500.,1)].mean(0),S,A,H,d)[0])
    np.savez(f'/root/j/lat/{coin}_{a}.npz',**o);return o
if __name__=='__main__':
    co,a,b=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);t=time.time();o=blk(co,a,b);print(co,a,'%.0fs'%(time.time()-t),{f'{int(d)}':[round(float(o[f'{m}{int(d)}'].mean()),2) for m in 'ABCRX'] for d in DL},flush=True)
