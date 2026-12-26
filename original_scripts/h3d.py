import sys;sys.path.insert(0,'/root/code')
from h3c import *
# training period only (2023-05 to 2024-12)
def nw(y):
    n=len(y);l=int(4*(n/100)**(2/9));e=y-y.mean();v=(e@e)/n+2*sum((1-j/(l+1))*(e[j:]@e[:-j])/n for j in range(1,l+1));return y.mean()/np.sqrt(v/n)
B_=dict(A=29.81,B=25.49,R=24.91)
for c in('BTC','ETH','SOL'):
    X=build(c,'2023-05-13','2024-12-31 16:00');w=fitZ(X);z=np.c_[np.ones(len(X)),X.f3,X.B]@w;gr=np.quantile(z,np.linspace(0,1,41));best=None
    for a in gr:
        for b in gr:
            if b<=a:
                q=rule(z,a,b);s=score(X,q,B_['R'],LAM[c])
                if best is None or s['J']>best[0]: best=(s['J'],q,s,a,b)
    J,q,s,a,b=best;yr=len(X)/1095;rho=X.r.values*8/8760*(1+s['mu']);sw=np.abs(np.diff(np.r_[0,q]));o={}
    for k,cc in B_.items(): y=q*(X.g.values-rho)-cc*1e-4/2*sw;y[-1]-=cc*1e-4/2*q[-1];o[k]=(round(y.sum()/yr*100,2),round(nw(y),1))
    print(c,'T/yr %.1f'%s['T'],'J by cost (%%/yr, t):'%(),o,'RL-B %.3f%%p RL-A %.3f%%p'%(o['R'][0]-o['B'][0],o['R'][0]-o['A'][0]),'exact RL-B %.3f RL-A %.3f'%(.0058*s['T'],.049*s['T']),'margin mu %.2f'%s['mu'])
