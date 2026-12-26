import numpy as np,gzip,orjson,collections,pickle
DT=np.dtype([('ts','<u8'),('uid','<u4'),('bld','?'),('st','<u1'),('ask','?'),('px','<u4'),('sz','<u4'),('oid','<u8'),('td','<u4'),('tc','<i4'),('trg','?'),('ist','?'),('hc','?'),('pt','?'),('ro','?'),('ot','<u1'),('tif','<u1'),('tpx','<u4'),('osz','<u4')])
a=np.frombuffer(gzip.open('/root/d/raw/20251201/sol_00.data.gz').read(),DT)
dec=lambda x:(x&((1<<29)-1))/10.0**(x>>29)
new={};rem={};upd=collections.defaultdict(list);seq=[]
for i,l in enumerate(gzip.open('/root/d/raw/ex0.gz')):
    if b'"SOL"' not in l: continue
    d=orjson.loads(l);k=d['raw_book_diff'];o=d['oid']
    if k=='remove': rem[o]=i
    elif 'new' in k: new[o]=(i,float(d['px']),float(k['new']['sz']),d['side'])
    else: upd[o].append((i,float(k['update']['origSz']),float(k['update']['newSz'])))
print('diffs new',len(new),'rem',len(rem),'upd',sum(map(len,upd.values())))
op=a[a['st']==1];S=dict(zip(op['oid'].tolist(),range(len(op))))
c=collections.Counter();c2=collections.Counter()
psz=dec(op['sz']);ppx=dec(op['px']);
for j in range(len(op)):
    o=int(op['oid'][j]);k=(int(op['ot'][j]),int(op['tif'][j]))
    if o in new:
        c[k+('in',)]+=1
        if abs(new[o][2]-psz[j])>1e-6: c2[k+('szdiff',)]+=1
        if abs(new[o][1]-ppx[j])>1e-6: c2[k+('pxdiff',)]+=1
    else: c[k+('out',)]+=1
print(c.most_common(30));print(c2)
print('new not in open',len(set(new)-set(S)))
x=list(set(new)-set(S))[:5]
for o in x: print(new[o],a[a['oid']==o])
tm=a[np.isin(a['st'],[2,5,7,10,11,12,13,14,16])];T=set(tm['oid'].tolist())
print('rem not in term',len(set(rem)-T),'term&new not rem',len((T&set(new))-set(rem)))
# order of events inside a block
b=a['ts'];u,s,n=np.unique(b,return_index=True,return_counts=True)
i=np.argsort(-n)[50]; blk=a[s[i]:s[i]+n[i]];print('one block statuses',''.join('Rocmifbu?t......................'[min(x,30)] for x in blk['st'].tolist())[:300]);print('tif',''.join(str(x) for x in blk['tif'].tolist())[:300])
