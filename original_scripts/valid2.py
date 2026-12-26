import sys;sys.path.insert(0,'/root/code')
from env import *
R=[]
CO=sys.argv[1]
for day in (2,6):
    K=load([day],coin=CO,leg='/root/d/fut/')
    for h in (3,15):
        a,rest=orders(day,h,CO);ts=a['ts'].astype('i8')
        o=a[rest&(a['st']==1)];ot=o['ts'].astype('i8');px=np.round(dec(o['px'])*TICKS[CO]).astype('i4');ask=o['ask'].astype('u1')
        # keep orders that joined or improved the best price
        i=np.searchsorted(K['bt'],ot,'left')-1;b=np.where(ask==1,K['ba'][i],K['bb'][i]);k=(np.where(ask==1,px<=b,px>=b))&(ot>=t0(day,h))&(o['tif']==0)
        o,ot,px,ask=o[k],ot[k],px[k],ask[k]
        T=a[~rest];s=np.argsort(T['oid'],kind='stable');T=T[s];j=np.searchsorted(T['oid'],o['oid']);j2=np.minimum(j,len(T)-1);has=T['oid'][j2]==o['oid']
        end=np.where(has,T['ts'][j2].astype('i8'),0)
        f=np.load(f'/root/d/feat/{CO}_{day:02d}.npz');fo,ft=f['fo'],f['ft'];s=np.argsort(fo,kind='stable');fs=fo[s];j=np.searchsorted(fs,o['oid']);j3=np.minimum(j,len(fs)-1);fil=fs[j3]==o['oid'];tf=np.where(fil,ft[s][j3],0)
        k=has&(end>ot);o,ot,px,ask,end,fil,tf=[x[k] for x in(o,ot,px,ask,end,fil,tf)];n=len(o)
        lim=np.where(fil,tf+60*10**9,end-1).astype('i8');out=np.zeros(n,'i8');ot=ot.copy()
        L.predict(l(n),p(ask),p(px),p(ot),p(lim),p(out))
        early=fil&(out>0)&(out<tf);wrong=~fil&(out>0);d=(out-tf)[fil&(out>0)]/1e9
        R.append((day,h,n,fil.sum(),early.sum(),wrong.sum(),(~fil).sum(),(d==0).mean(),(d<=1).mean(),np.median(d),(fil&(out==0)).sum()))
        print(day,h,'orders',n,'filled',fil.sum(),'| predicted earlier than real %.4f'%(early.sum()/fil.sum()),'| predicted fill but really cancelled %.6f'%(wrong.sum()/max((~fil).sum(),1)),'| same block %.3f'%(d==0).mean(),'within 1s %.3f'%(d<=1).mean(),'within 5s %.3f'%(d<=5).mean(),flush=True)
        if day==2 and h==3:
            x=np.where(wrong)[0][:3];print('  ex wrong',[(int(o['oid'][i]),int(ask[i]),int(px[i]),(out[i]-ot[i])/1e9,(end[i]-ot[i])/1e9) for i in x])
