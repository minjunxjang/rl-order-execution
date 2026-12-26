import sys;sys.path.insert(0,'/root/code')
from lib import *
import pickle,time,os
import build as B0
CO,SC=B0.CO,B0.SC
L=B0.L;p=B0.p;l=C.c_long
R=pickle.load(open('/root/d/passA_%s.pkl'%CO,'rb'))
SW=sorted({r[0][0] for r in R if not r[3]})
def load(d):
    A=[]
    for h in range(24):
        a,rest=orders(d,h,CO)
        A.append((a['ts'].astype('i8'),a['oid'].copy(),np.round(np.nan_to_num(dec(a['px']))*SC).clip(0,131071).astype('i4'),dec(a['sz']).astype('f8'),a['ask'].astype('u1'),np.where(rest,1,a['st']).astype('u1')));del a,rest
    E=[]
    for i in range(6): E.append(np.concatenate([x[i] for x in A]));A=[tuple(None if j==i else y for j,y in enumerate(x)) for x in A]
    if d in SW:
        k=np.argsort(E[0],kind='stable')
        for i in range(6): E[i]=E[i][k]
        del k
        key=E[1]*np.uint64(32)+E[5]                        # an (order, status) pair repeats only for copied records
        k=np.argsort(key,kind='stable');q=key[k];w=np.zeros(len(q),bool);w[1:]=(q[1:]==q[:-1])&(E[0][k][1:]==E[0][k][:-1])
        dup=np.zeros(len(q),bool);dup[k]=w;del k,q,w,key
        if dup.any(): print('  duplicate records dropped',dup.sum(),flush=True);E=[x[~dup] for x in E]
    return E
# real gaps: from the union of record times
pe=None;G=[]
seen=[(r[1],r[2]) for r in R]
if __name__=='__main__':
    cl=np.concatenate([r[5] for r in R]);un=np.concatenate([r[6] for r in R])
    ph=cl[~np.isin(cl['oid'],un['oid'])];ph=ph[np.unique(ph['oid'],return_index=True)[1]]
    ms=un[~np.isin(un['oid'],cl['oid'])];arr=ms['ts'].astype('i8')-ms['td'].astype('i8')*10**6;k=arr>=t0(1);ms=ms[k];arr=arr[k]
    print('never closed',len(ph),'opened unseen',len(ms),flush=True)
    fl={}
    for d in range(1,32):
        for h in range(24):
            z=B0.trades(d,h);k=np.isin(z['pas'],ms['oid'])
            for o,s in zip(z['pas'][k].tolist(),z['sz'][k].tolist()): fl[o]=fl.get(o,0)+s
    msz=np.where(ms['st']==5,0,dec(ms['sz']))+np.array([fl.get(o,0) for o in ms['oid'].tolist()])
    L.init();s=B0.seeds();L.seed(l(len(s[0])),*map(p,s));last=None;used=np.zeros(len(ph),bool);inj=np.zeros(len(ms),bool)
    for d in range(1,32):
        t=time.time();E0=load(d);ts=E0[0]
        u=ts if last is None else np.concatenate([[last],ts]);g=np.where(np.diff(u)>3e9)[0];gaps=[(int(u[i]),int(u[i+1])) for i in g];last=int(ts[-1])
        E=[tuple(E0)+(np.full(len(ts),2,'i1'),)];del E0
        for g0,g1 in gaps:
            k=(ph['ts'].astype('i8')<=g0)&~used;used|=k;n=k.sum();E.append((np.full(n,g0+1,'i8'),ph['oid'][k],np.zeros(n,'i4'),np.zeros(n),np.zeros(n,'u1'),np.full(n,2,'u1'),np.zeros(n,'i1')))
            q=(arr>g0-10**9)&(arr<=g1)&~inj;inj|=q;o=np.where(q)[0];o=o[np.argsort(arr[o])];n=len(o)
            E.append((np.full(n,g1-1,'i8'),ms['oid'][o],np.round(dec(ms['px'][o])*SC).astype('i4'),msz[o],ms['ask'][o].astype('u1'),np.full(n,1,'u1'),np.ones(n,'i1')))
        if gaps:
            E=[np.concatenate(x) for x in zip(*E)];k=np.lexsort((np.arange(len(E[0])),E[6],E[0]));E=[x[k].copy() for x in E]
        else: E=list(E[0])
        ts,oid,px,sz,ask,kind,_=E;del E
        Z=[B0.trades(d,h) for h in range(24)];Z={k:np.concatenate([z[k] for z in Z]) for k in Z[0]};k=np.argsort(Z['t'],kind='stable');Z={q:v[k] for q,v in Z.items()}
        sn=np.zeros(86400,SD);qa=np.zeros((86400,2,LV,MO),'i8');qs=np.zeros((86400,2,LV,MO),'f4');FF=[];BB=[]
        for h in range(24):
            hi=t0(d,h)+3600*10**9 if h<23 else 2**62
            lo=t0(d,h) if h>0 else 0
            i0,i1=np.searchsorted(ts,[lo,hi]);j0,j1=np.searchsorted(Z['t'],[lo,hi]);n=i1-i0;m=j1-j0
            e=[x[i0:i1].copy() for x in (ts,oid,px,sz,ask,kind)];z={k:v[j0:j1].copy() for k,v in Z.items()};tp=np.round(z['px']*SC).astype('i4');fa=np.zeros(m,'i8')
            bt=np.zeros(n+m+1,'i8');b1,b2=np.zeros(n+m+1,'i4'),np.zeros(n+m+1,'i4');q1,q2=np.zeros(n+m+1,'f4'),np.zeros(n+m+1,'f4');nb=C.c_long(0);nf=C.c_long(0);st=np.zeros(6,'i8');i=h*3600
            L.hour(l(n),*map(p,e),l(m),p(z['t']),p(z['pas']),p(tp),p(z['sz']),p(z['agg']),C.c_int64(t0(d,h)),C.c_int(3600),p(sn[i:]),p(qa[i:]),p(qs[i:]),C.byref(nf),p(fa),C.byref(nb),p(bt),p(b1),p(b2),p(q1),p(q2),p(st))
            FF.append((z['t'],tp,z['sz'],z['buy'],fa,z['pas']));k=nb.value;BB.append((bt[:k],b1[:k],b2[:k],q1[:k],q2[:k]))
        f=[np.concatenate(x) for x in zip(*FF)];b=[np.concatenate(x) for x in zip(*BB)]
        ok=np.ones(86400,bool)
        for g0,g1 in gaps: ok[max(0,(g0-t0(d))//10**9-61):max(0,(g1-t0(d))//10**9+61)]=False
        np.savez(f'/root/d/feat/{CO}_{d:02d}.npz',sn=sn,qa=((np.minimum(qa,t0(31)+2*86400*10**9)-t0(1))//10**6).clip(-1,None).astype('i4'),qs=qs,ft=f[0],fp=f[1],fz=f[2],fb=f[3],fa=f[4],fo=f[5],bt=b[0],bb=b[1],ba=b[2],bqb=b[3],bqa=b[4],ok=ok)
        x=(sn['ba']-sn['bb'])[ok];print(d,'gaps min',[round((y-w)/6e10,1) for w,y in gaps],'ok %.3f'%ok.mean(),'spread %.2f'%x.mean(),'crossed sec',(x<=0).sum(),'orders at best %.1f'%((sn['nb']+sn['na'])/2).mean(),'px',sn['bb'][ok].min()/SC,sn['ba'][ok].max()/SC,'unk fills %.4f'%(f[4]<0).mean(),st.tolist(),round(time.time()-t),'s',flush=True)
