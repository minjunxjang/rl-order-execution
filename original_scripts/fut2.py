# Binance USDT-M perpetual: funding and 1h candles for the training period only, SOL trades for 2025-12-01..12 only
import requests,io,zipfile,numpy as np,pandas as pd,os
R='https://data.binance.vision/data/futures/um/';D='/root/d/fut/';os.makedirs(D,exist_ok=True)
def get(u):
    r=requests.get(R+u,timeout=180)
    if r.status_code!=200: print('miss',u,r.status_code,flush=True);return None
    z=zipfile.ZipFile(io.BytesIO(r.content));b=z.read(z.namelist()[0]);h=b[:40].decode()[0].isalpha();return pd.read_csv(io.BytesIO(b),header=0 if h else None)
import sys
for c in('ETH','BTC','SOL'):
  for d in range(1 if c!='SOL' else 13,32):
    x=get(f'daily/aggTrades/{c}USDT/{c}USDT-aggTrades-2025-12-{d:02d}.zip');x.columns=['id','p','q','f','l','t','m'];t=x.t.values.astype('i8');assert 1.7e12<t[0]<1.8e12
    np.savez(D+f'{c}_{d:02d}.npz',t=t*10**6,p=x.p.values.astype('f8'),q=x.q.values.astype('f4'),m=x.m.astype(str).str.lower().values=='true')
  print(c,'ok',flush=True)
print('DONE')
