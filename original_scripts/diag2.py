import sys;sys.path.insert(0,'/root/code')
from lib import *
z=np.load('/root/d/feat/SOL_12.npz');bt,bb,ba=z['bt'],z['bb'],z['ba'];bad=ba<=bb;i=np.argmax(bad)
print('first locked hour',(bt[i]-t0(12))/3.6e12,bb[i-2:i+3],ba[i-2:i+3])
for d in(12,):
    for h in range(24):
        a=np.frombuffer(gzip.open(f'/root/d/sol/202512{d:02d}/sol_{h:02d}.data.gz').read(),DT);ts=a['ts'].astype('i8');u=np.unique(ts);g=np.diff(u)
        f=open(f'/root/d/sol/202512{d:02d}/sol_{h:02d}.data.gz','rb')
        k=np.isin(a['st'],[1]).sum(),np.isin(a['st'],[2,5]).sum()
        dup=len(a)-len(np.unique(a))
        print(h,len(a),'maxgap s %.1f'%(g.max()/1e9),'start %.1f'%((u[0]-t0(d,h))/1e9),'end %.1f'%((u[-1]-t0(d,h))/1e9),'open/term',k,'sorted',(np.diff(ts)>=0).all(),'dup',dup)
