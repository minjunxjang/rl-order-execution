# relative momentum among BTC, ETH, SOL perpetuals. Rules picked on 2023-05..2024-12, then checked on the untouched earlier years
import numpy as np,pandas as pd
D='/root/d/uni/';M=['BTC','ETH','SOL'];COST=dict(A=9.79,B=6.09,R=5.56)
P=pd.concat([pd.read_pickle(D+'px_old.pkl')[M],pd.read_pickle(D+'px.pkl')[M]]);P=P[~P.index.duplicated()].sort_index();F=pd.concat([pd.read_pickle(D+'bf_old.pkl')[M],pd.read_pickle(D+'bf.pkl')[M]]);F=F[~F.index.duplicated()].sort_index()
P=P[P.index<'2025-01-01'].dropna();F=F.reindex(P.index).fillna(0).shift(-1).fillna(0);R=(P.shift(-1)/P-1).fillna(0);lp=np.log(P)
def run(L,H,lag=1):
    s=(lp-lp.shift(L)).rank(axis=1);w=s.sub(s.mean(axis=1),axis=0);w=w.div(w.abs().sum(axis=1),axis=0).fillna(0);w=w.rolling(H,min_periods=1).mean().shift(lag).fillna(0)
    return (w*(R-F)).sum(axis=1),w.diff().abs().sum(axis=1).fillna(0),w
def day(x): return x.groupby(x.index.date).sum()
def line(r,t,a,b):
    r,t=r[a:b],t[a:b];y=len(r)/8760;T=t.sum()/2/y;o='gross %6.1f%% T %4.0f be %5.1f |'%(r.sum()/y*100,T,r.sum()/(t.sum()/2)*1e4)
    for k,c in COST.items(): x=day(r-c*1e-4/2*t);o+=' %s net %6.1f%% (t %.1f)'%(k,x.sum()/y*100,x.mean()/x.std()*len(x)**.5)
    return o
if __name__=='__main__':
    print(P.index[0],P.index[-1],len(P))
    for L,H in((72,4),(72,8),(72,24),(24,8),(24,4),(168,8),(336,8),(336,24)):
        r,t,w=run(L,H);print('look',L,'hold',H);[print('   ',n,line(r,t,a,b)) for n,a,b in(('picked 2023-05~2024-12','2023-05-01','2024-12-31 23:00'),('earlier 2020-10~2023-04','2020-10-01','2023-04-30 23:00'))]
        print('     by year gross',{y:round(r[str(y)].sum()*100,1) for y in range(2020,2025)})
