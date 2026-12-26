import sys;sys.path.insert(0,'/root/code')
from env import *
import time
days=list(range(1,11));K=load(days);H=60;s0=starts(K,10,H);day=s0//86400;print('starts',len(s0),'basis bp mean',np.nanmean(K['bas'][K['ok']]).round(2),'sd',np.nanstd(K['bas'][K['ok']]).round(2),flush=True)
S=np.concatenate([s0,s0]);A=np.repeat([1,0],len(s0))
def rt(c): return c[:len(s0)]+c[len(s0):]     # entry + exit
def se(x): m=np.array([x[day==d].mean() for d in np.unique(day)]);return m.std(ddof=1)/np.sqrt(len(m))
for d in(500.,900.):
    t=time.time();o={}
    for nm,m in(('A',0),('B',1)):
        c,k,mk=run(m,S,A,H,d);o[nm]=rt(c);print(d,nm,'round trip %.3f bp'%o[nm].mean(),'(se %.3f)'%se(o[nm]),'maker share %.3f'%mk.mean(),'wait s %.1f'%k.mean(),'| entry %.2f exit %.2f'%(c[:len(s0)].mean(),c[len(s0):].mean()),flush=True)
    for ci,nn in((0,'imb'),(1,'cnt'),(2,'dep5')):
        for kap in(-.8,-.6,-.4,-.2,0,.2):
            L.rule(f8(kap),C.c_int(ci),f8(1e9),C.c_int(0));c,k,mk=run(2,S,A,H,d);x=rt(c);print(d,'C',nn,kap,'%.3f'%x.mean(),'minus B %.3f (se %.3f)'%((x-o['B']).mean(),se(x-o['B'])),'maker %.3f'%mk.mean(),'wait %.1f'%k.mean(),flush=True)
    lo=np.zeros(len(S));L.lowrun(l(len(S)),p(S.astype('i8')),p(A.astype('u1')),C.c_int(H),f8(d),p(lo));print(d,'perfect foresight %.3f'%rt(lo).mean(),round(time.time()-t),'s',flush=True)
