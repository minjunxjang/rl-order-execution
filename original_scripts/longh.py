# training/validation days only: does a longer deadline make waiting for a good price gap worth more?
import sys;sys.path.insert(0,'/root/code')
from try3 import *
for leg,fee,nm in(('/root/d/fut/',5.,'perp'),('/root/d/spot/',10.,'spot')):
    K=load(list(range(1,13)),leg=leg);L.fees(f8(1.5),f8(4.5),f8(fee));g=np.where(K['ok'],K['bas'],np.nan);h=g[:len(g)//3600*3600].reshape(-1,3600)
    print(nm,'gap sd overall %.2f, within an hour %.2f, mean range in an hour (5-95%%) %.2f'%(np.nanstd(g),np.nanmean(np.nanstd(h,1)),np.nanmean(np.nanpercentile(h,95,1)-np.nanpercentile(h,5,1))))
    s=starts(K,20,3500);day=s//86400;tr=day<10;S=np.concatenate([s,s]);A=np.repeat([1,0],len(s));n=len(s);rt=lambda c:c[:n]+c[n:];b=rt(run(1,S,A,240)[0])
    for H in(240,900,1800,3400):
        o=[]
        for f in('bas600','bas3600'):
            for kap in(-.2,.2,.6,1.,1.5,2.,3.):
                L.rule(f8(kap),C.c_int(ZN.index(f)),f8(1e9),C.c_int(0));c,k,m=run(2,S,A,H);x=rt(c);o.append((round((x-b)[tr].mean(),3),f,kap,'val %.3f (%.3f)'%summ(x[~tr],b[~tr],s[~tr]//3600),'maker %.2f wait %.0f'%(m.mean(),k.mean())))
        print('  deadline',H,min(o),flush=True)
