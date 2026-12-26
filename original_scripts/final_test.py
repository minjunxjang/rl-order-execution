# the one-time test. usage: final_test.py dry (2025-12-11..12, checks the code) | final_test.py TEST (2025-12-13..31)
import sys;sys.path.insert(0,'/root/code')
from try4 import *
import json
from scipy.stats import norm,t as tdist
MODE=sys.argv[1];days=[[11,12]] if MODE=='dry' else [list(range(13,19)),list(range(19,25)),list(range(25,32))];H=240;CO=('BTC','ETH','SOL')
def nw(x):
    n=len(x);l_=int(4*(n/100)**(2/9));e=x-x.mean();v=e@e/n+2*sum((1-j/(l_+1))*(e[j:]@e[:-j])/n for j in range(1,l_+1));return x.mean(),np.sqrt(v/n)
if __name__=='__main__':
    X={};hour={};mk={}
    for c in CO:
        fc=json.load(open(f'/root/d/fin_{c}.json'))
        for blk in days:
            # one extra day in front so that every rolling state is warm at midnight
            K=load([blk[0]-1]+blk,coin=c,leg='/root/d/fut/');L.fees(f8(1.5),f8(4.5),f8(0.));L.oneleg(C.c_int(1));cfg(ALL,OWN)
            s=starts(K,60,H+10);s=s[s>=86400];day=blk[0]-1+s//86400;S=np.concatenate([s,s]);A=np.repeat([1,0],len(s));n=len(s);rt=lambda x:x[:n]+x[n:]
            for d in(500,900):
                o={'A':rt(run(0,S,A,H,d)[0]),'B':rt(run(1,S,A,H,d)[0])};r=fc[str(d)];L.rule(f8(r['kappa']),C.c_int(ZN.index(r['state'])),f8(1e9),C.c_int(0));o['C']=rt(run(2,S,A,H,d)[0]);q=[];mm=[]
                for sd in(1,2):
                    th=np.load(f'/root/d/fin_{c}_{d}_{sd}.npy');v,k,m=evalp(th,S,A,H,d);q.append(rt(v));mm.append(m.mean())
                o['R']=np.mean(q,0)
                for m in o:
                    for j in blk: X[(c,d,m,j)]=o[m][day==j].mean();hour[(c,d,m,j)]=o[m][(day==j)&(s%3600==0)].mean()
                for j in blk: mk[(c,d,j)]=np.mean(mm)
        print(c,'done',flush=True)
    al=[j for b in days for j in b];Y=lambda c,d,m,Q=X:np.array([Q[(c,d,m,j)] for j in al]);M=lambda d,m,Q=X:np.mean([Y(c,d,m,Q) for c in CO],0)
    json.dump({'|'.join(map(str,k)):float(v) for k,v in X.items()},open(f'/root/d/final_{MODE}.json','w'));P={}
    for d in(500,900):
        print('\ndelay',d,'mean cost',{m:round(M(d,m).mean(),3) for m in 'ABCR'},'by coin',{c:{m:round(Y(c,d,m).mean(),2) for m in 'ABCR'} for c in CO})
        for m in 'ABC':
            x=M(d,m)-M(d,'R');a,b=nw(x);P[(d,m)]=norm.sf(a/b);print('  %s-R %.3f se %.3f t %.2f p %.2g (t18 p %.2g) days>0 %d/%d'%(m,a,b,a/b,norm.sf(a/b),tdist.sf(a/b,max(len(x)-1,1)),(x>0).sum(),len(x)),'| by coin',{c:'%.2f (t %.1f)'%(lambda u:(u[0],u[0]/u[1]))(nw(Y(c,d,m)-Y(c,d,'R'))) for c in CO},'| hourly starts %.2f (se %.2f)'%nw(M(d,m,hour)-M(d,'R',hour)))
    z=norm.ppf(1-.05/6);cU={c:nw(Y(c,500,'R'))[0]+z*nw(Y(c,500,'R'))[1] for c in CO};json.dump(dict(p=dict(H1=max(P[(500,'A')],P[(500,'B')]),H2=max(P[(900,'A')],P[(900,'B')]),H1a=P[(500,'C')]),cU=cU,cost={m:{c:Y(c,500,m).mean() for c in CO} for m in 'ABCR'}),open(f'/root/d/final_{MODE}_p.json','w'))
    print('\np',json.load(open(f'/root/d/final_{MODE}_p.json'))['p'],'cU',cU)
