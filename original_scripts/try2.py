import sys;sys.path.insert(0,'/root/code')
from rl import *
import multiprocessing as mp
OWN=['logq','frac','dist','logc','qxbehind']
SETS={'base':(['imb'],['logq'],[]),'base+own':(['imb'],OWN,[]),
 'bas':(['imb','bas60','bas600'],OWN,[]),
 'all':(['imb','cnt','dep5','spr','flow1','flow5','pret1','pret5','sret1','sret5','bas60','bas600','bas3600','vol60','sflow1','sflow5','lown','lopp'],OWN,[])}
def job(a):
    nm,ps,n=a;mk,own,q=SETS[nm];NP=cfg(mk,own,q);t=time.time();TH=train2(K,NP,n=n,passes=ps);return nm,ps,n,NP,TH,time.time()-t
if __name__=='__main__':
    K=load(list(range(1,13)));ok=K['ok'].copy();K['ok']=ok&(np.arange(K['N'])<10*86400)
    J=[('all',1,300000),('base',1,300000),('base+own',1,300000),('bas',1,300000),('all',2,300000),('all',1,900000)]
    with mp.Pool(2) as P: R=P.map(job,J,chunksize=1)
    K['ok']=ok;s0=starts(K,10,60);day=s0//86400;va=s0[day>=10];tr=s0[day<10]
    for nm,ps,nn,NP,TH,tt in R:
        cfg(*SETS[nm][:2],SETS[nm][2]);np.save(f'/root/d/th2_{nm}_{ps}_{nn}.npy',TH)
        for lab,s in(('val 11-12',va),('train cross-day',tr)):
            S=np.concatenate([s,s]);A=np.repeat([1,0],len(s));n=len(s);cb,_,_=run(1,S,A);b=cb[:n]+cb[n:]
            if lab[0]=='v': c,k,m=evalp(TH.mean(0),S,A)
            else:
                f=(S//86400)%2;c=np.zeros(2*n);k=np.zeros(2*n);m=np.zeros(2*n)
                for g in(0,1): q=f==g;c[q],k[q],m[q]=evalp(TH[1-g],S[q],A[q])
            x=c[:n]+c[n:];D=summ(x,b,s//3600);print(nm,ps,nn,NP,lab,'B %.3f RL %.3f'%(b.mean(),x.mean()),'RL-B %.3f (se %.3f)'%D,'maker %.3f wait %.1f'%(m.mean(),k.mean()),'%.0fs'%tt,flush=True)
