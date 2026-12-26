# perpetual-perpetual: Hyperliquid order hedged with a Binance perpetual market order. Training days 1-10, validation 11-12 only.
import sys;sys.path.insert(0,'/root/code')
from try4 import *
H=240
def jobp(a):
    d,sd=a;NP=cfg(ALL,OWN);return a,train2(K,NP,n=1500000,H=H,d=d,BL=B2,seed=sd)
if __name__=='__main__':
    K=load(list(range(1,13)),leg='/root/d/fut/');L.fees(f8(1.5),f8(4.5),f8(5.0));ok=K['ok'].copy()
    g=K['bas'][ok];print('basis mean %.2f sd %.2f'%(g.mean(),g.std()))
    s=starts(K,10,600);day=s//86400;tr=day<10;S=np.concatenate([s,s]);A=np.repeat([1,0],len(s));n=len(s);rt=lambda c:c[:n]+c[n:];RES={}
    for d in(500.,900.):
        a,ka,ma=run(0,S,A,H,d);b,kb,mb=run(1,S,A,H,d);RES[f'A{int(d)}']=rt(a);RES[f'B{int(d)}']=B=rt(b);print('delay',int(d),'A train %.3f val %.3f | B train %.3f val %.3f'%(rt(a)[tr].mean(),rt(a)[~tr].mean(),B[tr].mean(),B[~tr].mean()))
        for f,G_ in(('imb',(-.95,-.8,-.6,-.4)),('bas60',(-1,-.6,-.4,-.3,-.2,-.1,0,.1,.2))):
            o=[]
            for kap in G_:
                L.rule(f8(kap),C.c_int(ZN.index(f)),f8(1e9),C.c_int(0));x=rt(run(2,S,A,H,d)[0]);o.append((round((x-B)[tr].mean(),3),kap,round(x[tr].mean(),3),round(x[~tr].mean(),3),'val d %.3f (%.3f)'%summ(x[~tr],B[~tr],s[~tr]//3600)));RES[f'{f}{int(d)}_{kap}']=x
            print('  rule',f,min(o),flush=True)
    K['ok']=ok&(np.arange(K['N'])<10*86400)
    with mp.Pool(2) as P: R=P.map(jobp,[(500.,1),(900.,1),(500.,2),(900.,2)],chunksize=1)
    K['ok']=ok
    for (d,sd),TH in R:
        cfg(ALL,OWN);np.save(f'/root/d/thpp_{int(d)}_{sd}.npy',TH);c,k,m=cross(TH,S,A,H,d);v,kv,mv=evalp(TH.mean(0),S,A,H,d);x=np.where(tr,rt(c),rt(v));B=RES[f'B{int(d)}'];RES[f'R{int(d)}_{sd}']=x
        q=np.r_[tr,tr];fee=np.where(m>0,6.5,9.5);dd=np.array([(x-B)[day==j].mean() for j in range(12)])
        print('delay',int(d),'seed',sd,'R train %.3f d %.3f (%.3f)'%(x[tr].mean(),*summ(x[tr],B[tr],s[tr]//3600)),'val %.3f d %.3f (%.3f)'%(x[~tr].mean(),*summ(x[~tr],B[~tr],s[~tr]//3600)),'maker %.3f fees %.2f hidden %.2f'%(m[q].mean(),2*fee[q].mean(),2*(c-fee)[q].mean()),'days neg',(dd<0).sum(),flush=True)
    np.savez('/root/d/res_pp.npz',s=s,**RES)
