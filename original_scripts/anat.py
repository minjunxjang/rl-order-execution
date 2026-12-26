import sys;sys.path.insert(0,'/root/code')
from try4 import *
K=load(list(range(1,13)));NP=cfg(ALL,OWN);TH=np.load('/root/d/th5_final_500_1.npy');s=starts(K,10,600);day=s//86400;H=240
q=s[(day<10)&(s%60==0)];S=np.concatenate([q,q]);A=np.repeat([1,0],len(q));lo=np.zeros(len(S));L.lowrun(l(len(S)),p(S.astype('i8')),p(A.astype('u1')),C.c_int(H),f8(500.),p(lo));n=len(q);print('perfect foresight H240 %.2f'%(lo[:n]+lo[n:]).mean())
for kap in(-.4,-.3,-.2,-.1,0,.2):
    L.rule(f8(kap),C.c_int(ZN.index('bas60')),f8(1e9),C.c_int(0));S=np.concatenate([s,s]);A=np.repeat([1,0],len(s));n=len(s);b=run(1,S,A,H)[0];x=run(2,S,A,H)[0];d=(x-b);d=d[:n]+d[n:];print('bas60 rule',kap,'train %.3f val %.3f'%(d[day<10].mean(),d[day>=10].mean()))
# breakdown of the hidden cost: maker/taker shares and fees
c,k,m=cross(TH,S,A,H);tr=np.r_[day<10,day<10];cb,kb,mb=run(1,S,A,H)
for nm,cc,mm,kk in(('B',cb,mb,kb),('R',c,m,k)): 
    f=np.where(mm>0,11.5,14.5);print(nm,'fees per round trip %.2f'%(2*f[tr].mean()),'hidden %.2f'%(2*(cc-f)[tr].mean()),'maker share %.3f'%mm[tr].mean(),'wait median %.0f mean %.0f s'%(np.median(kk[tr]),kk[tr].mean()))
# reading of the policy: coefficients of (cancel minus hold) at the front, standardised, long remaining time
T=TH.mean(0)[0];sd=K['Z'][5000:864000].reshape(-1,len(ZN)).std(0);w=(T[1,2]-T[1,1])[1:1+len(ALL)]*np.array([sd[ZN.index(x)] for x in ALL]);o=np.argsort(-abs(w));print('cancel minus hold at front:',[(ALL[i],round(w[i],3)) for i in o[:7]])
w=(T[0,1]-T[0,0])[1:1+len(ALL)]*np.array([sd[ZN.index(x)] for x in ALL]);o=np.argsort(-abs(w));print('wait minus post with no order:',[(ALL[i],round(w[i],3)) for i in o[:7]])
