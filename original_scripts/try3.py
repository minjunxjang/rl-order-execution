import sys;sys.path.insert(0,'/root/code')
from rl import *
import multiprocessing as mp
OWN=['logq','frac','dist','logc','qxbehind']
ALL=['imb','cnt','dep5','spr','flow1','flow5','pret1','pret5','sret1','sret5','bas60','bas600','bas3600','vol60','sflow1','sflow5','lown','lopp']
Q=[(x,x) for x in('imb','cnt','dep5','bas60','bas600','sret1','sret5','pret5','sflow5')]+[('bas60',x) for x in('imb','dep5','sret1','vol60','sflow1','bas600','pret1')]+[('vol60',x) for x in('imb','dep5','sret1','bas600')]+[('spr','imb'),('imb','dep5')]
BL120=[(1,1),(2,2),(3,4),(5,7),(8,12),(13,20),(21,40),(41,400)]
def job(a):
    nm,q,n,H=a;NP=cfg(ALL,OWN,Q if q else ());t=time.time();TH=train2(K,NP,n=n,H=H,BL=BL120 if H>60 else BL);return nm,q,n,H,NP,TH,time.time()-t
def cross(TH,S,A,H,d=500.):
    f=(S//86400)%2;c=np.zeros(len(S));k=np.zeros(len(S));m=np.zeros(len(S))
    for g in(0,1): q=f==g;c[q],k[q],m[q]=evalp(TH[1-g],S[q],A[q],H,d)
    return c,k,m
if __name__=='__main__':
    K=load(list(range(1,13)));ok=K['ok'].copy();K['ok']=ok&(np.arange(K['N'])<10*86400)
    J=[('all3M',0,3000000,60),('quad900k',1,900000,60),('H120',0,900000,120),('H30',0,900000,30),('H300',0,600000,300)]
    with mp.Pool(2) as P: R=P.map(job,J,chunksize=1)
    K['ok']=ok;s0=starts(K,10,300);day=s0//86400;va=s0[day>=10];tr=s0[day<10]
    for nm,q,nn,H,NP,TH,tt in R:
        cfg(ALL,OWN,Q if q else ());np.save(f'/root/d/th3_{nm}.npy',TH)
        for lab,s in(('val',va),('cross-day',tr)):
            S=np.concatenate([s,s]);A=np.repeat([1,0],len(s));n=len(s);cb,_,mb=run(1,S,A,H);b=cb[:n]+cb[n:];b60=run(1,S,A,60)[0];b60=b60[:n]+b60[n:]
            c,k,m=evalp(TH.mean(0),S,A,H) if lab=='val' else cross(TH,S,A,H)
            x=c[:n]+c[n:];D=summ(x,b,s//3600);D2=summ(x,b60,s//3600);print(nm,'H',H,NP,lab,'B %.3f RL %.3f'%(b.mean(),x.mean()),'RL-B %.3f (se %.3f)'%D,'| vs B60 %.3f (%.3f)'%D2,'maker %.3f wait %.1f'%(m.mean(),k.mean()),'%.0fs'%tt,flush=True)
