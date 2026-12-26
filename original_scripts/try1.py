import sys;sys.path.insert(0,'/root/code')
from rl import *
import multiprocessing as mp
SETS={'base':(['imb'],['logq'],[]),
 'all':(['imb','cnt','dep5','spr','flow1','flow5','pret1','pret5','sret1','sret5','bas60','bas600','bas3600','vol60','sflow1','sflow5','lown','lopp'],['logq','frac','dist','logc','qxbehind','age'],[])}
def job(nm):
    mk,own,q=SETS[nm];NP=cfg(mk,own,q);t=time.time();TH=train(K,NP,n=40000,verbose=nm=='all');return nm,NP,TH,time.time()-t
if __name__=='__main__':
    K=load(list(range(1,13)));kk=dict(K)
    # training days 1-10 only
    ok=K['ok'].copy();K['ok']=ok&(np.arange(K['N'])<10*86400)
    with mp.Pool(2) as P: R=P.map(job,list(SETS),chunksize=1)
    K['ok']=ok;s0=starts(K,10,60);day=s0//86400
    va=s0[day>=10];tr=s0[day<10]
    for nm,NP,TH,tt in R:
        cfg(*SETS[nm][:2],SETS[nm][2]);np.save(f'/root/d/th_{nm}.npy',TH)
        for lab,s in(('val 11-12',va),('train cross-day',tr)):
            S=np.concatenate([s,s]);A=np.repeat([1,0],len(s));n=len(s);cb,_,_=run(1,S,A);b=cb[:n]+cb[n:];ca,_,_=run(0,S,A)
            if lab[0]=='v': c,k,m=evalp(TH.mean(0),S,A)
            else:
                f=(S//86400)%2;c=np.zeros(2*n);k=np.zeros(2*n);m=np.zeros(2*n)
                for g in(0,1): q=f==g;c[q],k[q],m[q]=evalp(TH[1-g],S[q],A[q])
            x=c[:n]+c[n:];D=summ(x,b,s//3600);print(nm,NP,lab,'A %.3f B %.3f RL %.3f'%((ca[:n]+ca[n:]).mean(),b.mean(),x.mean()),'RL-B %.3f (se %.3f)'%D,'maker %.3f wait %.1f'%(m.mean(),k.mean()),'%.0fs'%tt,flush=True)
