# slow separate simulator in plain python for any latency (December data), against the fast one
import sys;src=open('/root/code/indepR2.py').read().split('\n')
CO,DD,n,DM=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]);pol=sys.argv[5]
t='\n'.join(src[:54]);t=t.replace("BASE[:]=[2026,7];TICKS['SOL']=1000;","").replace("TH=np.load(f'/root/j/pol/test_{CO}_{BK}_500_1.npy');PRI=4*10**8;","TH=np.load(POL);PRI=0;").replace("D=5*10**8","D=DM*10**6").replace("/root/j/feat/","/root/d/feat/").replace("/root/j/spot/","/root/d/spot/").replace("CO,DD,BK=sys.argv[1],int(sys.argv[2]),sys.argv[4];","").replace("n=int(sys.argv[3]);","")
a=t.index('def ep(');t=t[:a]+'''def ep(s0,sell):
    sg=1 if sell else -1;o=None;ref=mid[s0];S=sm[s0];W=max(1,-(-D//G));k=0;done=lambda p,t,f:sg*((ref-p/TKS)+(spot(t,sell)-S))/S*1e4+f
    while True:
        s=s0+k;now=sec[s];cls,ow=own(s,sell,o);u=3
        if k<H:
            if BP: u=1 if cls==1 else 0
            else:
                m=market(s,sell);x=np.concatenate([[1],m,ow,np.outer(ow,m).ravel()]);Q={a:TH[k,cls,a]@x for a in AL[cls]};u=min(Q,key=Q.get)
        if o is not None:
            T=fill(o,now,now+(G if u==1 else D),sell)
            if T is not None: return done(o[0],T+D,11.5)
        if u==1: k+=1;continue
        B,A=book(now+D)
        if u==3: return done(B if sell else A,now+D,14.5)
        o=None
        if u==0:
            p=int(sn['ba'][s] if sell else sn['bb'][s])
            if (p>B) if sell else (p<A):
                o=(p,now+D);T=fill(o,now+D,now+W*G,sell)
                if T is not None: return done(p,T+D,11.5)
        k+=W
'''
POL=pol;BP=0;exec(t)
rng=np.random.default_rng(3);s=rng.choice([x for x in range(3700,86000,60) if ok[x-60:x+260].all()],n);a=rng.integers(0,2,n);x=np.array([ep(int(i),bool(j)) for i,j in zip(s,a)]);BP=1;xb=np.array([ep(int(i),bool(j)) for i,j in zip(s,a)])
from lat import *
K=setup(CO,'dec',[DD]);cfg(ALL,OWN);y=evalp(TH,s,a,H,float(DM))[0];yb=run(1,s,a,H,float(DM))[0];print(CO,DD,DM,'ms runs',n,'| R same %d, mean slow %.4f fast %.4f | B same %d, mean slow %.4f fast %.4f'%((abs(x-y)<.01).sum(),x.mean(),y.mean(),(abs(xb-yb)<.01).sum(),xb.mean(),yb.mean()))
