# training period only (2023-05..2024-12): net profit of the three-coin funding strategy for a list of round-trip costs, rule re-chosen for each cost
import sys;sys.path.insert(0,'/root/code')
import h3pp as M,h3chk as V
from h3pp import *
M.feats=V.variant('fund');X0={c:pan(c) for c in('BTC','ETH','SOL')}
def series(c,cc):
    X=X0[c];m=len(X)//2;o=[];T=0
    for tr_,te in((X[:m],X[m:]),(X[m:],X[:m])):
        w,a,b=choose(tr_,'spot',cc,LAM[c]);q=rule2(M.feats(te,'spot')@w,a,b,False);k=margins(te,q,LAM[c],'spot');y,t=pnl(te,q,cc,k,'spot');o.append(pd.Series(y,index=te.index));T+=t
    return pd.concat(o).sort_index(),T
def port(cc):
    S={c:series(c,cc) for c in X0};P=pd.DataFrame({c:S[c][0] for c in S}).fillna(0).mean(axis=1);yr=len(X0['BTC'])/1095;d=P.groupby(P.index.date).sum();return P.sum()/yr*100,np.mean([S[c][1] for c in S])/yr,nw(d.values)
if __name__=='__main__':
    for a in sys.argv[1:]:
        nm,A,B,R=a.split(':');o={k:port(float(v)) for k,v in dict(A=A,B=B,R=R).items()};print(nm,' | '.join('%s c %.2f J %.2f%% trips %.1f t %.1f'%(k,float(v),*o[k]) for k,v in dict(A=A,B=B,R=R).items()),flush=True)
