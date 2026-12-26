# slow re-computation of the level-2 queue estimates and of whole level-2 policies' fills, in plain python
import sys;sys.path.insert(0,'/root/code');from l2abl import *
co,d=sys.argv[1],int(sys.argv[2]);K=setup2(co,[d-1,d]);sn=K['sn'];ft,fp,fb,fa=[K[k] for k in('ft','fp','fb','fa')];z=FZ[0];qs=K['qs'].reshape(-1,2,3,32);T0=K['T0'];SEC=10**9
def lvl(a,p_,s):
    b=int(sn['ba'][s] if a else sn['bb'][s]);x=p_-b if a else b-p_
    if x<0: return 0.
    if x==0: return float(sn['qa'][s] if a else sn['qb'][s])
    return None if x>=3 else float(qs[s,a,x].sum())
def est(a,p_,ta,s0,s1):
    V=lvl(a,p_,s0);q=[V,V]
    for s in range(s0,s1):
        t=T0+s*SEC;i,j=np.searchsorted(ft,t,'right'),np.searchsorted(ft,t+SEC,'right');w=(fb[i:j]==a)&(fp[i:j]==p_);X=float(z[i:j][w].sum(dtype='f8'));q=[max(x-X,0) for x in q];W=lvl(a,p_,s+1)
        if W is not None:
            if V is not None:
                left=max(V-X,0);net=W-left
                if net<0: q=[q[0] if left>0 else 0.,q[1]*W/left if left>0 else 0.]
                elif s==s0: q=[x+net*(ta-t)/SEC for x in q]
            q=[min(x,W) for x in q]
        V=W
    return q
rng=np.random.default_rng(3);L.ownfeat2.restype=None;n=4000;S=rng.integers(86400+3600,2*86400-400,n).astype('i8');A=rng.integers(0,2,n).astype('u1');h=rng.integers(1,90,n).astype('i8');P=np.where(A==1,sn['ba'][S],sn['bb'][S]).astype('i4');ta=T0+S*SEC+5*10**8;o=np.zeros((n,2));L.ownfeat2(l(n),p(A),p(S),p(P),p(ta),p(h),p(o))
m=np.array([est(int(A[i]),int(P[i]),int(ta[i]),int(S[i]),int(S[i]+h[i])) for i in range(n)]);e=abs(m-o)/(1+m);print(co,d,'estimates compared',n,'max relative gap %.2g'%e.max(),'share above 1e-3: %.4f'%(e>1e-3).mean())
