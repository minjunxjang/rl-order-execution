import sys;sys.path.insert(0,'/root/code');from l2abl import *
K=setup2('SOL',list(range(10,16)));dn=np.arange(K['N'])//86400+10;s=starts(K,60,H+10);s=s[dn[s]>=11];S=np.concatenate([s,s]);A=np.repeat([1,0],len(s));m=len(s);z=np.load('/root/j/out/dec10_SOL_11.npz')
b=run(1,S,A,H,500.)[0];cfg(ALL,OWN);r=evalp(np.load('/root/j/pol/dec10_SOL_11_500_1.npy'),S,A,H,500.)[0]
print('same starts',np.array_equal(s,z['s']),'max diff B',abs(b[:m]+b[m:]-z['B500']).max(),'R',abs(r[:m]+r[m:]-z['R500']).max())
rng=np.random.default_rng(0);q=rng.choice(np.flatnonzero(K['ok'][3600:-400])+3600,200000).astype('i8');a=rng.integers(0,2,len(q)).astype('u1')
for h in (1,3,10,30,60):
    x=np.zeros(len(q),'f4');y=x.copy();ok=np.zeros(len(q),'u1');L.quecmp(l(len(q)),p(a),p(q),f8(500.),C.c_int(h),p(x),p(y),p(ok));w=ok>0;u,v=x[w],y[w]
    print('after %2ds n %d true mean %.0f est mean %.0f corr(log) %.3f median |err|/true %.2f'%(h,w.sum(),u.mean(),v.mean(),np.corrcoef(np.log1p(u),np.log1p(v))[0,1],np.median(abs(u-v)/np.maximum(u,1))))
for fl in range(4): l2(0,fl);t=time.time();c,_,k=run(1,S,A,H,500.);print('B under fill rule',fl,'%.3f'%(2*c.mean()),'maker %.3f'%k.mean(),'%.1fs'%(time.time()-t))
