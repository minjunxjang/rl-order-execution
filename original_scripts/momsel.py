# choose one relative-momentum rule on data up to 2024-12-31 only. Criterion fixed beforehand: largest mean net profit after the RL cost.
import numpy as np,pandas as pd,json
D='/root/d/uni/';M=['BTC','ETH','SOL']
def hl():
    o={}
    for c in M: x=pd.DataFrame(json.load(open(f'/root/d/raw/funding_{c}.json')));o[c]=pd.Series(x.fundingRate.astype(float).values,index=pd.to_datetime(x.time,unit='ms').dt.round('h')).groupby(level=0).last()
    return pd.DataFrame(o)
def data(P,BF,cut='2023-05-14'):
    """returns per hour held and funding paid by a long at the end of that hour: Binance rates before `cut`, Hyperliquid afterwards"""
    P=P[~P.index.duplicated()].sort_index().dropna();h=hl().reindex(P.index).fillna(0);b=BF.reindex(P.index).fillna(0);F=pd.concat([b[P.index<cut],h[P.index>=cut]]);return P,F.shift(-1).fillna(0),(P.shift(-1)/P-1).fillna(0)
def weights(P,L,H,lag=1):
    lp=np.log(P);s=(lp-lp.shift(L)).rank(axis=1);w=s.sub(s.mean(axis=1),axis=0);w=w.div(w.abs().sum(axis=1),axis=0).fillna(0);return w.rolling(H,min_periods=1).mean().shift(lag).fillna(0)
def pnl(w,R,F,c): return (w*(R-F)).sum(axis=1)-(w.diff().abs().fillna(w.abs())*pd.Series(c)*1e-4/2).sum(axis=1)
if __name__=='__main__':
    P=pd.concat([pd.read_pickle(D+'px_old.pkl')[M],pd.read_pickle(D+'px.pkl')[M]]);B=pd.concat([pd.read_pickle(D+'bf_old.pkl')[M],pd.read_pickle(D+'bf.pkl')[M]]);B=B[~B.index.duplicated()].sort_index();P,F,R=data(P[P.index<'2025-01-01'],B)
    cost={}
    for c in M:
        z=np.load(f'/root/d/tv_{c}.npz');tr=z['s']//86400<10;cost[c]={m:z[m+'500'][tr].mean() for m in 'ABCR'}
    cost=pd.DataFrame(cost);print(cost.round(3));t=slice('2020-10-01','2024-12-31 23:00');y=len(P[t])/8760;o=[]
    for L in(24,72,168,336):
        for H in(4,8,24):
            w=weights(P,L,H);x={m:pnl(w,R,F,cost.loc[m])[t] for m in 'ABR'};tu=w.diff().abs()[t].sum()/2/y;d=x['R'].groupby(x['R'].index.date).sum();o.append((L,H,tu.sum(),*[x[m].sum()/y*100 for m in 'ABR'],d.mean()/d.std()*len(d)**.5,(x['R']-x['B']).sum()/y*100,(x['R']-x['A']).sum()/y*100,d.std()*365**.5*100,*(tu/tu.sum()).round(3)))
    o=pd.DataFrame(o,columns='L H T A B R t_R R-B R-A vol wB wE wS'.split());print(o.round(2).to_string());b=o.loc[o.R.idxmax()];print('chosen',int(b.L),int(b.H))
