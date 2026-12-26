import sys;sys.path.insert(0,'/root/code')
from rl import *
K=load(list(range(1,11)));s=starts(K,10,60);S=np.concatenate([s,s]);A=np.repeat([1,0],len(s));n=len(s);rt=lambda c:c[:n]+c[n:]
cb,kb,mb=run(1,S,A);b=rt(cb);print('B',b.mean())
for f in('bas60','bas600','bas3600','sret1','sret5','pret5','flow5','sflow1','sflow5'):
    for kap in((-1.,-.5,0,.5) if f[:3]=='bas' else (-.5,-.2,0.) if 'flow' in f else (-3,-1.5,-.5)):
        L.rule(f8(kap),C.c_int(ZN.index(f)),f8(1e9),C.c_int(0));c,k,m=run(2,S,A);d=summ(rt(c),b,s//86400);print(f,kap,'%.3f (%.3f)'%d,'maker %.2f wait %.0f'%(m.mean(),k.mean()),flush=True)
# anatomy of B: what happens around passive fills
z=K['Z'];a=A.astype(int)
print('sd of basis change over 1,5,20,60s:',[round(float(np.nanstd(K['bas'][h:]-K['bas'][:-h])),2) for h in(1,5,20,60)])
b0=K['bas'];x=z[:,1,ZN.index('bas60')];
for h in(1,5,20,60): print('slope of basis change over',h,'s on bas60: %.3f'%np.polyfit(x[4000:-h],(b0[4000+h:]-b0[4000:-h]),1)[0],' on bas600 %.3f'%np.polyfit(z[4000:-h,1,ZN.index('bas600')],(b0[4000+h:]-b0[4000:-h]),1)[0])
