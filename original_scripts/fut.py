# Binance USDT-M perpetual: funding and 1h candles for the training period only, SOL trades for 2025-12-01..12 only
import requests,io,zipfile,numpy as np,pandas as pd,os
R='https://data.binance.vision/data/futures/um/';D='/root/d/fut/';os.makedirs(D,exist_ok=True)
def get(u):
    r=requests.get(R+u,timeout=180)
    if r.status_code!=200: print('miss',u,r.status_code,flush=True);return None
    z=zipfile.ZipFile(io.BytesIO(r.content));b=z.read(z.namelist()[0]);h=b[:40].decode()[0].isalpha();return pd.read_csv(io.BytesIO(b),header=0 if h else None)
for c in('BTC','ETH','SOL'):
    f=[];k=[]
    for m in pd.period_range('2023-04','2024-12',freq='M'):
        x=get(f'monthly/fundingRate/{c}USDT/{c}USDT-fundingRate-{m}.zip')
        if x is not None: x.columns=['t','iv','r'];f.append(x)
        x=get(f'monthly/klines/{c}USDT/1h/{c}USDT-1h-{m}.zip')
        if x is not None: x=x.iloc[:,:6];x.columns=['t','o','h','l','c','v'];k.append(x)
    f=pd.concat(f);k=pd.concat(k);f.to_pickle(D+f'fund_{c}.pkl');k.to_pickle(D+f'k1h_{c}.pkl');print(c,len(f),f.iv.value_counts().to_dict(),pd.to_datetime([f.t.min(),f.t.max()],unit='ms'),len(k),flush=True)
for d in range(1,13):
    x=get(f'daily/aggTrades/SOLUSDT/SOLUSDT-aggTrades-2025-12-{d:02d}.zip');x.columns=['id','p','q','f','l','t','m']
    t=x.t.values.astype('i8');assert 1.7e12<t[0]<1.8e12
    np.savez(D+f'SOL_{d:02d}.npz',t=t*10**6,p=x.p.values.astype('f8'),q=x.q.values.astype('f4'),m=x.m.astype(str).str.lower().values=='true');print(d,len(x),flush=True)
print('DONE')
