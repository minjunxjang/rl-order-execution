# funding arbitrage, training period only (2023-05-13 .. 2024-12-31): spot hedge vs Binance perpetual hedge
import sys;sys.path.insert(0,'/root/code')
from h3c import *
T0,T1='2023-05-13','2024-12-31 16:00'
def pan(c):
    f,F,S=panel(c);k=pd.DataFrame(json.load(open(D+f'candle_8h_{c}.json')));k.index=pd.to_datetime(k.t,unit='ms',utc=True);hi,lo=k.h.astype(float),k.l.astype(float)
    b=pd.read_pickle(f'/root/d/fut/fund_{c}.pkl');b=pd.Series(b.r.astype(float).values,index=pd.to_datetime(b.t,unit='ms',utc=True).dt.round('h') if hasattr(pd.to_datetime(b.t,unit='ms',utc=True),'dt') else None);b=b[~b.index.duplicated()]
    q=pd.read_pickle(f'/root/d/fut/k1h_{c}.pkl');P=pd.Series(q.o.astype(float).values,index=pd.to_datetime(q.t.values,unit='ms',utc=True));P=P[~P.index.duplicated()]
    t=F.index[(F.index>=T0)&(F.index<=T1)];F=F.reindex(t);S=S.reindex(t);P=P.reindex(t)
    cs=lambda x:x.cumsum().reindex(t,method='ffill').fillna(0)
    fh=cs(f);fb=cs(b);X=pd.DataFrame(dict(F=F,S=S,P=P,hi=hi.reindex(t),lo=lo.reindex(t),r=rf.reindex(t,method='ffill')))
    X['fh']=fh.shift(-1)-fh;X['fb']=fb.shift(-1)-fb;X['fh3']=(fh-fh.shift(3))/3;X['fb3']=(fb-fb.shift(3))/3
    X['Bs']=F/S-1;X['Bp']=F/P-1;X['ds']=X.Bs.shift(-1)-X.Bs;X['dp']=X.Bp.shift(-1)-X.Bp
    return X.dropna()
def rule2(z,a,b,two):
    q=np.zeros(len(z));s=0
    for i,v in enumerate(z):
        if s==1 and v<b: s=0
        elif s==-1 and v>-b: s=0
        if s==0:
            if v>a: s=1
            elif two and v<-a: s=-1
        q[i]=s
    return q
def margins(X,q,lam,kind):
    """smallest collateral (share of notional) that is never liquidated while a position is held, on 8h highs and lows"""
    F,hi,lo=X.F.values,X.hi.values,X.lo.values;mu=mv=0;e=None;p=0
    for i in range(len(q)):
        if q[i]!=p and q[i]: e=F[i]
        if q[i]: mu=max(mu,hi[i]/e*(1+lam)-1);mv=max(mv,1-lo[i]/e*(1-lam))
        p=q[i]
    return (1+mu) if kind=='spot' else mu+mv
def pnl(X,q,c,cap,kind):
    g=(X.fh-X.ds) if kind=='spot' else (X.fh-X.fb-X.dp);p=np.r_[0,q[:-1]];tr=np.abs(q-p)
    y=q*g.values-np.abs(q)*X.r.values*8/8760*cap-c*1e-4/2*tr;y=y.copy();y[-1]-=c*1e-4/2*abs(q[-1]);return y,tr.sum()/2+abs(q[-1])/2
def feats(X,kind): return np.c_[np.ones(len(X)),X.fh3,X.Bs] if kind=='spot' else np.c_[np.ones(len(X)),X.fh3-X.fb3,X.Bp]
def target(X,kind): return (X.fh-X.ds).values if kind=='spot' else (X.fh-X.fb-X.dp).values
def choose(X,kind,c,lam):
    w=np.linalg.lstsq(feats(X,kind),target(X,kind),rcond=None)[0];z=feats(X,kind)@w;gr=np.quantile(z,np.linspace(0,1,41));two=kind!='spot';best=None
    if two: gr=np.unique(np.r_[gr,0])
    for a in gr:
        if two and a<0: continue
        for b in gr:
            if b>a: continue
            q=rule2(z,a,b,two)
            if not q.any(): continue
            cap=margins(X,q,lam,kind);y,T=pnl(X,q,c,cap,kind);J=y.sum()
            if best is None or J>best[0]: best=(J,a,b)
    return w,best[1],best[2]
def nw(y):
    n=len(y);l=int(4*(n/100)**(2/9));e=y-y.mean();v=(e@e)/n+2*sum((1-j/(l+1))*(e[j:]@e[:-j])/n for j in range(1,l+1));return y.mean()/np.sqrt(v/n) if v>0 else 0
COST={'spot':dict(A=29.81,B=25.49,R=24.91),'perp':dict(A=20.25,B=16.31,R=15.75)}
if __name__=='__main__':
    for c in('BTC','ETH','SOL'):
        X=pan(c);yr=len(X)/1095;m=len(X)//2;print('\n',c,len(X),X.index[0],X.index[-1],'| mean per yr %%: HL funding %.1f BN funding %.1f diff %.1f'%(X.fh.sum()/yr*100,X.fb.sum()/yr*100,(X.fh-X.fb).sum()/yr*100),'| basis sd bp spot %.1f perp %.1f'%(X.Bs.std()*1e4,X.Bp.std()*1e4),'rf %.1f'%(X.r.mean()*100))
        for kind in('spot','perp'):
            for how in('in-sample','half-swap'):
                o={}
                for nm,cc in COST[kind].items():
                    if how=='in-sample':
                        w,a,b=choose(X,kind,cc,LAM[c]);q=rule2(feats(X,kind)@w,a,b,kind!='spot');parts=[(X,q)]
                    else:
                        parts=[]
                        for tr_,te in((X[:m],X[m:]),(X[m:],X[:m])):
                            w,a,b=choose(tr_,kind,cc,LAM[c]);parts.append((te,rule2(feats(te,kind)@w,a,b,kind!='spot')))
                    Y=[];T=0;raw=fd=0;caps=[]
                    for x,q in parts:
                        cap=margins(x,q,LAM[c],kind);y,t=pnl(x,q,cc,cap,kind);Y.append(y);T+=t;caps.append(cap);fd+=(q*(x.fh-(x.fb if kind!='spot' else 0))).sum();raw+=(q*target(x,kind)).sum()
                    y=np.concatenate(Y);qq=np.concatenate([p[1] for p in parts]);o[nm]=(y.sum()/yr*100,T/yr,nw(y),fd/yr*100,raw/yr*100,np.max(caps),np.abs(qq).mean(),(qq<0).mean())
                print(' ',kind,how,' | '.join('%s J %.2f T %.1f t %.1f (funding %.1f gross %.1f cap %.2f in %.2f short-side %.2f)'%((k,)+v) for k,v in o.items()),flush=True)
