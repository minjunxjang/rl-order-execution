import sys;sys.path.insert(0,'/root/code')
from try3 import *
K=load(list(range(1,13)));cfg(ALL,OWN);s=starts(K,10,600);day=s//86400;R={}
S=np.concatenate([s,s]);A=np.repeat([1,0],len(s));n=len(s);rt=lambda c:c[:n]+c[n:]
R['A']=rt(run(0,S,A)[0])
for H in(60,120,240,480,600): R[f'B{H}']=rt(run(1,S,A,H)[0])
va=np.repeat(day>=10,1)
for H in(120,240,480,600):
    TH=np.load(f'/root/d/th4_H{H}.npy');x=cross(TH,S,A,H)[0];v=evalp(TH.mean(0),S,A,H)[0];v2=np.r_[day>=10,day>=10];x[v2]=v[v2];R[f'R{H}']=rt(x)
TH=np.load('/root/d/th3_all3M.npy');x=cross(TH,S,A,60)[0];v=evalp(TH.mean(0),S,A,60)[0];x[v2]=v[v2];R['R60']=rt(x)
np.savez('/root/d/res_cross.npz',s=s,**R)
for a,b in((60,120),(120,240),(240,480),(480,600)):
    for lab,q in(('val',day>=10),('cross',day<10)): print(f'R{b}-R{a}',lab,'%.3f (se %.3f)'%summ(R[f'R{b}'][q],R[f'R{a}'][q],s[q]//3600))
for H in(240,480):
    d=R[f'R{H}']-R[f'B{H}'];sc=s%3600
    for lab,q in(('hourly (first 10s after settlement)',sc==0),('every 10 min',sc%600==0),('every minute',sc%60==0),('all',sc>=0)):
        m=np.array([d[q&(day==j)].mean() for j in range(12)]);sd=m.std(ddof=1);print(H,lab,'n/day %.0f'%(q.sum()/12),'mean %.3f'%d[q].mean(),'daily sd %.3f'%sd,'SE with 19 days %.3f'%(sd/19**.5),'detectable (5%%,80%%) %.2f bp'%(2.487*sd/19**.5))
    sc=s%3600;print('cost level just after settlement (0-300s) B %.2f R %.2f ; rest B %.2f R %.2f'%(R[f'B{H}'][sc<300].mean(),R[f'R{H}'][sc<300].mean(),R[f'B{H}'][sc>=300].mean(),R[f'R{H}'][sc>=300].mean()))
    print('RL-B by day',[round(d[day==j].mean(),2) for j in range(12)])
print({k:round(v[day<10].mean(),3) for k,v in R.items()});print({k:round(v[day>=10].mean(),3) for k,v in R.items()})
