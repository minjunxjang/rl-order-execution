import sys;sys.path.insert(0,'/root/code')
from lib import *
import os,time
L=C.CDLL('/root/code/pre.so');p=lambda x:x.ctypes.data_as(C.c_void_p);l=C.c_long
CO=os.environ.get('COIN','SOL');SC=TICKS[CO]
def trades(d,h,coin=None):
    coin=coin or CO
    z=np.load(f'/root/d/tr/{coin}_202512{d:02d}_{h:02d}.npz');return {k:z[k] for k in z.files}
def seeds():
    a=np.load(f'/root/d/seed_raw_{CO}.npy');S=t0(1)
    r=((a['ot']==0)&(a['tif']<=1)&(a['ist']==False)&(a['st']!=9))
    a=a[r];arr=a['ts'].astype('i8')-a['td'].astype('i8')*10**6
    sz=np.where(a['st']==5,0,dec(a['sz'])).astype('f8');fl={}
    for d in range(1,32):
        for h in range(24):
            z=trades(d,h);k=np.isin(z['pas'],a['oid'])
            for o,s in zip(z['pas'][k].tolist(),z['sz'][k].tolist()): fl[o]=fl.get(o,0)+s
    sz+=np.array([fl.get(o,0) for o in a['oid'].tolist()])
    k=np.lexsort((a['oid'],arr));return a['oid'][k].copy(),arr[k].copy(),np.round(dec(a['px'][k])*SC).astype('i4'),sz[k].copy(),a['ask'][k].astype('u1')
