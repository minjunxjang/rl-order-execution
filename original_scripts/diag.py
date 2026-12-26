import sys;sys.path.insert(0,'/root/code')
from lib import *
z=np.load('/root/d/feat/SOL_02.npz');bt,bb,ba=z['bt'],z['bb'],z['ba'];i=np.argmax(ba<=bb);print(i,dt.datetime.utcfromtimestamp(bt[i]/1e9),bb[i-3:i+4],ba[i-3:i+4],(bt[i]-t0(2))/3.6e12)
h=int((bt[i]-t0(2))//(3600*10**9));P=bb[i],ba[i]
A=[]
for hh in range(24):
    a=np.frombuffer(gzip.open(f'/root/d/sol/20251202/sol_{hh:02d}.data.gz').read(),DT);A.append((hh,a))
# which side stuck: later persistently best
b2,a2=bb[-1],ba[-1];print('end best',b2,a2)
a=A[h][1];x=a[(a['ts'].astype('i8')==bt[i])];print(len(x));
for ask,p in((0,bb[i]),(1,ba[i])):
    q=x[(x['ask']==ask)&(np.round(dec(x['px'])*100)==p)];print(ask,p,len(q));
    for o in np.unique(q['oid'])[:6]:
        for hh,y in A[h:h+2]: 
            r=y[y['oid']==o]
            if len(r): print(hh,[(int(v['ts'])-int(bt[i]),int(v['st']),int(v['ot']),int(v['tif']),float(dec(v['px'])),float(dec(v['sz'])),int(v['td'])) for v in r])
