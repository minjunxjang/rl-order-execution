import sys;sys.path.insert(0,'/root/code')
from h3b import *
LAM={'BTC':.0125,'ETH':.02,'SOL':.025}
def fitZ(X): 
    A=np.c_[np.ones(len(X)),X.f3,X.B];w=np.linalg.lstsq(A,X.g.values,rcond=None)[0];return w
def score(X,q,c,lam,mu=None):
    yr=len(X)/1095;ent=(q==1)&(np.r_[0,q[:-1]]==0);T=ent.sum();F=X.F.values
    if T==0: return dict(G=0,T=0,J=0,mu=0,tim=0)
    # smallest margin that is never liquidated while held (checked on 8h prices)
    m=0;e=None
    for i in range(len(q)):
        if ent[i]: e=F[i]
        if q[i] and i+1<len(F): m=max(m,F[i+1]/e*(1+lam)-1)
    mu=m if mu is None else mu
    rho=X.r.values*8/8760*(1+mu);G=(q*(X.g.values-rho)).sum();return dict(G=G/yr*100,T=T/yr,J=(G-c*1e-4*T)/yr*100,mu=mu,tim=q.mean(),raw=(q*X.g.values).sum()/yr*100)
if __name__=='__main__':
    C_={'A':29.8,'B':25.5,'RL':25.0}
    for c in('BTC','ETH','SOL'):
        X=build(c,'2023-05-13','2024-12-31 16:00');w=fitZ(X);z=np.c_[np.ones(len(X)),X.f3,X.B]@w;print(c,'coef',w.round(4))
        gr=np.quantile(z,np.linspace(0,1,41));best={}
        for a in gr:
            for b in gr:
                if b>a: continue
                q=rule(z,a,b);s=score(X,q,0,LAM[c])
                for k,cc in C_.items():
                    J=s['G']-cc*1e-2*s['T']
                    if k not in best or J>best[k][0]: best[k]=(J,a,b,s)
        for k,(J,a,b,s) in best.items(): print('  ',k,'J %.2f%%/yr'%J,'thr a %.2f b %.2f bp/8h'%(a*1e4,b*1e4),'T/yr %.1f'%s['T'],'G %.2f raw %.2f'%(s['G'],s['raw']),'mu %.2f'%s['mu'],'in mkt %.2f'%s['tim'],'breakeven c %.0f bp'%(s['G']/s['T']*100 if s['T'] else 0))
