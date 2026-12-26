# independent slow re-implementation of method B and A, straight from the event files
import sys;sys.path.insert(0,'/root/code')
from env import *
CO=sys.argv[1];DD=int(sys.argv[2]);K=load([DD],coin=CO,leg='/root/d/fut/');L.fees(f8(1.5),f8(4.5),f8(0.));L.oneleg(C.c_int(1));S0=t0(DD);rng=np.random.default_rng(5);n=400;s=rng.choice(starts(K,1,240),n);a=rng.integers(0,2,n)
f=np.load('/root/d/feat/'+CO+'_%02d.npz'%DD+'');ft,fp,fb,fa=f['ft'],f['fp'],f['fb'],f['fa'];bt,bb,ba=f['bt'],f['bb'],f['ba'];z=np.load('/root/d/fut/'+CO+'_%02d.npz'%DD+'');zt,zp,zm=z['t'],z['p'],z['m'];D=500*10**6;G=10**9
def book(t): i=np.nonzero(bt<=t)[0][-1];return bb[i],ba[i]
def spot(t,buy): i=np.nonzero((zt>=t)&(zm!=buy))[0][0];return zp[i]
def ref(t):
    B,A=book(t);x=np.nonzero(zt<=t)[0];u=x[~zm[x]][-1];v=x[zm[x]][-1];return (B+A)/2/TICKS[CO],(zp[u]+zp[v])/2
def B(s,sell,H=240):
    t=S0+int(s)*G;F,Sx=ref(t);o=None;sg=1 if sell else -1
    for k in range(H+1):
        now=t+k*G;b=book(now);own=b[1] if sell else b[0]
        nxt=None
        if k==H: nxt='X'
        elif o is None or (own<o[0] if sell else own>o[0]): nxt=own
        ev=[]
        def fill(o,u,v):
            m=(ft>u)&(ft<=v)&(fb.astype(bool)==bool(sell));x=m&(((fp>o[0]) if sell else (fp<o[0]))|((fp==o[0])&(fa>o[1])));y=(bt>u)&(bt<=v)&((bb>=o[0]) if sell else (ba<=o[0]))
            c=[q[0] for q in(ft[x],bt[y]) if len(q)];return min(c) if c else None
        if o is not None:
            T=fill(o,now,now+D if nxt is not None else now+G)
            if T: return sg*(F-o[0]/TICKS[CO])/Sx*1e4+1.5
        if nxt=='X': b=book(now+D);px=b[0] if sell else b[1];return sg*(F-px/TICKS[CO])/Sx*1e4+4.5
        if nxt is not None:
            b=book(now+D);o=None
            if (nxt>b[0]) if sell else (nxt<b[1]):
                o=(nxt,now+D);T=fill(o,now+D,now+G)
                if T: return sg*(F-o[0]/TICKS[CO])/Sx*1e4+1.5
x=np.array([B(i,j) for i,j in zip(s,a)]);c=run(1,s,a,240)[0];print('B: max difference bp',np.abs(x-c).max(),'mean',x.mean(),c.mean())
