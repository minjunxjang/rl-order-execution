import numpy as np,gzip,orjson,collections
DT=np.dtype([('ts','<u8'),('uid','<u4'),('bld','?'),('st','<u1'),('ask','?'),('px','<u4'),('sz','<u4'),('oid','<u8'),('td','<u4'),('tc','<i4'),('trg','?'),('ist','?'),('hc','?'),('pt','?'),('ro','?'),('ot','<u1'),('tif','<u1'),('tpx','<u4'),('osz','<u4')])
a=np.frombuffer(gzip.open('/root/d/raw/20251201/sol_00.data.gz').read(),DT)
dec=lambda x:(x&((1<<29)-1))/10.0**(x>>29)
print(len(a),'span s',(a['ts'][-1]-a['ts'][0])/1e9,'sorted',(np.diff(a['ts'].astype('i8'))>=0).all(),'blocks',len(np.unique(a['ts'])))
c=collections.Counter(zip(a['st'].tolist(),a['ot'].tolist(),a['tif'].tolist()));[print(k,v) for k,v in c.most_common(25)]
f=a[a['st']==5];print('filled',len(f),'sz==0',(dec(f['sz'])==0).mean());u,n=np.unique(f['oid'],return_counts=True);print('multi fill',(n>1).sum())
tr=[]
with open('/root/d/z/trades_2025_12.tar','rb') as h: h.seek(331796992);b=h.read(41102773)
import io
for l in gzip.open(io.BytesIO(b)):
    d=orjson.loads(l)
    if d['coin']=='SOL': tr.append(d)
print('trades',len(tr));print(tr[0]);print(tr[1]['time'],tr[-1]['time'])
import pickle;pickle.dump(tr,open('/root/d/raw/tr0.pkl','wb'))
# passive fill oids vs filled statuses
po={t['side_info'][1 if t['side']=='B' else 0]['oid'] for t in tr};ag={t['side_info'][0 if t['side']=='B' else 1]['oid'] for t in tr}
fo=set(f['oid'].tolist());ca=set(a['oid'][np.isin(a['st'],[2,7,10,11,12,13,14,16])].tolist())
print('passive oids',len(po),'in filled',len(po&fo),'in cancel',len(po&ca),'neither',len(po-fo-ca));print('aggr oids',len(ag),'filled',len(ag&fo),'cancel',len(ag&ca))
