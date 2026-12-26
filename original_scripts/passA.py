# find collection gaps, orders that were opened during a gap, and orders that vanished during a gap
import sys;sys.path.insert(0,'/root/code')
from lib import *
import pickle
from multiprocessing import Pool
def one(k):
    d,h=k;a,rest=orders(d,h);ts=a['ts'].astype('i8');srt=bool((np.diff(ts)>=0).all())
    u=np.unique(ts);g=np.diff(u);w=np.where(g>2e9)[0]
    O,To=a['oid'][rest],a['oid'][~rest]
    cl=np.setdiff1d(O,To)                    # opened, not closed in this hour
    un=a[~rest];un=un[(un['ot']==0)&(un['tif']<=1)&~np.isin(un['st'],[0,3,4,6,8,15,17])]
    un=un[~np.isin(un['oid'],O)]             # closed here, opened in an earlier file or never seen
    oi=a[rest];oi=oi[np.isin(oi['oid'],cl)]
    return k,int(u[0]),int(u[-1]),srt,[(int(u[i]),int(u[i+1])) for i in w],oi[['oid','ts']].copy(),un[['oid','ts','td','px','sz','ask','st']].copy()
if __name__=='__main__':
    K=[(d,h) for d in range(1,32) for h in range(24)]
    with Pool(2) as p: R=p.map(one,K,chunksize=6)
    pickle.dump(R,open('/root/d/passA.pkl','wb'))
    pe=None
    for r in R:
        g=r[4]+([(pe,r[1])] if pe and r[1]-pe>2e9 else []);pe=max(r[2],pe or 0)
        if not r[3] or g: print(r[0],'sorted',r[3],[(round((x-t0(*r[0]))/1e9,1),round((y-x)/1e9,1)) for x,y in g],flush=True)
