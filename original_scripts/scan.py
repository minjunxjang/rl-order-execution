# training period only: gross edge per round trip of long-short portfolios on Binance perpetual 1h prices (trade one hour after the signal)
import numpy as np,pandas as pd
D='/root/d/uni/';P=pd.read_pickle(D+'px.pkl');BF=pd.read_pickle(D+'bf.pkl');Q=pd.read_pickle(D+'qv.pkl')
P=P[(P.index>='2023-05-01')&(P.index<'2025-01-01')];C=[c for c in P if c!='MATIC'];P=P[C];lp=np.log(P);R=P.shift(-1)/P-1
F=BF.reindex(P.index)[C].fillna(0).shift(-1).fillna(0)   # funding settled at the end of each hour held
yr=len(P)/8760;cost=dict(A=9.79,B=6.09,R=5.56);half=len(P)//2
def book(sig,H,cols,lag=1):
    # overlapping portfolios: each hour 1/H of the book is renewed; gross exposure 1
    s=sig[cols];w=s.sub(s.mean(1),axis=0);w=w.div(w.abs().sum(1),axis=0).fillna(0);w=w.rolling(H,min_periods=1).mean() if H>1 else w;return w.shift(lag).fillna(0)
def ev(w):
    r=(w*R[w.columns]).sum(1).fillna(0)-(w*F[w.columns]).sum(1);t=w.diff().abs().sum(1).fillna(0);return r,t
def st(r,t):
    T=t.sum()/2/yr;g=r.sum()/yr*100;be=r.sum()/(t.sum()/2)*1e4;return g,T,be
def tst(x): 
    d=x.groupby(np.arange(len(x))//24).sum();return d.mean()/d.std()*np.sqrt(len(d))
if __name__=='__main__':
    maj=['BTC','ETH','SOL'];big=C;o=[]
    for nm,cols in(('26coins',big),('BTC-ETH-SOL',maj)):
        for L in(1,2,4,8,24,72,168,336):
            for H in(1,4,8,24,72,168):
                if H>L*3: continue
                w=book((lp-lp.shift(L)).rank(axis=1),H,cols);r,t=ev(w);g,T,be=st(r,t)
                o.append((nm,L,H,g,T,be,tst(r),st(r[:half],t[:half])[2],st(r[half:],t[half:])[2]))
    o=pd.DataFrame(o,columns='univ look hold gross_yr T be_bp t be_1st be_2nd'.split()).round(2)
    print('positive = momentum, negative = reversal; break-even is gross profit per round trip in bp');print(o.reindex(o.be_bp.abs().sort_values(ascending=False).index).head(24).to_string());print(o[o.look<=8].to_string())
