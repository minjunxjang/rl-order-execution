# orders already resting at 2025-12-01 00:00: found from their final record later in the month
import sys;sys.path.insert(0,'/root/code')
from lib import *
S=t0(1);out=[]
for d in range(1,32):
    for h in range(24):
        a=np.frombuffer(gzip.open(f'/root/d/sol/202512{d:02d}/sol_{h:02d}.data.gz').read(),DT)
        arr=a['ts'].astype('i8')-a['td'].astype('i8')*10**6
        x=a[(arr<S)&np.isin(a['st'],TERM+[9])]
        out.append(x)
    print(d,sum(map(len,out)),flush=True)
np.save('/root/d/seed_raw.npy',np.concatenate(out))
