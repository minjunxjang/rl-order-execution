import sys;sys.path.insert(0,'/root/code')
import h3pp as M
from h3pp import *
# is the 8h open just the previous close? how noisy is the measured price gap?
for c in('BTC','ETH','SOL'):
    k=pd.DataFrame(json.load(open(D+f'candle_8h_{c}.json')));k.index=pd.to_datetime(k.t,unit='ms',utc=True);k=k[(k.index>=T0)&(k.index<=T1)]
    o=k.o.astype(float);cl=k.c.astype(float).shift(1);v=(k.v.astype(float)*o);n=k.n
    d=((o/cl-1)*1e4).dropna();print(c,'open==prev close %.2f'%(d==0).mean(),'open/prevclose sd bp by half-year',d.groupby([d.index.year,(d.index.month>6)+1]).std().round(2).to_dict(),'trades per 8h median',n.groupby([n.index.year,(n.index.month>6)+1]).median().to_dict())
base=pan
def variant(v):
    def f(X,kind):
        if v=='now': B=X.Bs if kind=='spot' else X.Bp
        if v=='lag': B=(X.Bs if kind=='spot' else X.Bp).shift(1).bfill()
        fd=X.fh3 if kind=='spot' else X.fh3-X.fb3
        return np.c_[np.ones(len(X)),fd] if v=='fund' else np.c_[np.ones(len(X)),fd,B]
    return f
def ev(X,kind,cc,lam,how):
    m=len(X)//2;yr=len(X)/1095;P=[]
    for tr_,te in(((X[:m],X[m:]),(X[m:],X[:m])) if how=='half' else ((X,X),)):
        w,a,b=choose(tr_,kind,cc,lam);P.append((te,rule2(M.feats(te,kind)@w,a,b,kind!='spot')))
    Y=[];T=0;gr=fd=0;cp=[]
    for x,q in P: cap=margins(x,q,lam,kind);y,t=pnl(x,q,cc,cap,kind);Y.append(y);T+=t;cp.append(cap);gr+=(q*target(x,kind)).sum();fd+=(q*(x.fh-(x.fb if kind!='spot' else 0))).sum()
    y=np.concatenate(Y);return y.sum()/yr*100,T/yr,nw(y),fd/yr*100,gr/yr*100,max(cp),[round(Y[i].sum()/(len(Y[i])/1095)*100,1) for i in range(len(Y))]
if __name__=='__main__':
    for c in('BTC','ETH','SOL'):
        X=pan(c)
        for kind in('spot','perp'):
            for v in('now','lag','fund'):
                M.feats=variant(v);r={k:ev(X,kind,cc,LAM[c],'half') for k,cc in COST[kind].items()};i=ev(X,kind,COST[kind]['R'],LAM[c],'in')
                print(c,kind,v,'half-swap',' | '.join('%s J %.2f T %.0f t %.1f fund %.1f gross %.1f cap %.2f halves %s'%((k,)+x) for k,x in r.items()),'|| in-sample R J %.2f T %.0f'%i[:2],flush=True)
