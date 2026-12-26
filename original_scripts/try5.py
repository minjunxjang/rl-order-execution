import sys;sys.path.insert(0,'/root/code')
from try4 import *
def job5(a):
    nm,mk,own,n,H,d,sd=a;NP=cfg(mk,own);return a,NP,train2(K,NP,n=n,H=H,d=d,BL=B2,seed=sd)
if __name__=='__main__':
    K=load(list(range(1,13)));ok=K['ok'].copy();K['ok']=ok&(np.arange(K['N'])<10*86400)
    s=None;K['ok']=ok;s=starts(K,10,600);day=s//86400;S=np.concatenate([s,s]);A=np.repeat([1,0],len(s));n=len(s);rt=lambda c:c[:n]+c[n:];tr=day<10
    for d in(500.,900.):
        b=rt(run(1,S,A,240,d)[0]);print('delay',d,'A',rt(run(0,S,A,240,d)[0])[tr].mean().round(3),'B',b[tr].mean().round(3),b[~tr].mean().round(3))
        for f in('imb','bas60'):
            o=[]
            for kap in(-1.01,-.95,-.9,-.8,-.6,-.4) if f=='imb' else (-3,-2,-1.5,-1.25,-1,-.75,-.5):
                L.rule(f8(kap),C.c_int(ZN.index(f)),f8(1e9),C.c_int(0));x=rt(run(2,S,A,240,d)[0]);o.append((round((x-b)[tr].mean(),3),kap,'val %.3f (%.3f)'%summ(x[~tr],b[~tr],s[~tr]//3600)))
            print('  rule',f,'best',min(o),'| grid',[q[:2] for q in o],flush=True)
    K['ok']=ok&(np.arange(K['N'])<10*86400)
    J=[('final',ALL,OWN,1500000,240,500.,1),('final',ALL,OWN,1500000,240,900.,1),('final',ALL,OWN,1500000,240,500.,2),('final',ALL,OWN,1500000,240,900.,2)]
    J+=[(g,['imb']+G[g][0] if g!='base' else ['imb'],['logq'],600000,240,500.,sd) for sd in(2,3,4) for g in('base','noise','bas','sret','dep5')]
    with mp.Pool(2) as P:
        for a,NP,TH in P.imap(job5,J,chunksize=1):
            nm,mk,own,nn,H,d,sd=a;cfg(mk,own);np.save(f'/root/d/th5_{nm}_{int(d)}_{sd}.npy',TH);o=[]
            b=rt(run(1,S,A,H,d)[0]);c,k,m=cross(TH,S,A,H,d);v,_,_=evalp(TH.mean(0),S,A,H,d);x=np.where(tr,rt(c),rt(v))
            print(nm,int(d),'seed',sd,'cross RL %.3f d %.3f (%.3f)'%(x[tr].mean(),*summ(x[tr],b[tr],s[tr]//3600)),'val RL %.3f d %.3f (%.3f)'%(x[~tr].mean(),*summ(x[~tr],b[~tr],s[~tr]//3600)),flush=True)
