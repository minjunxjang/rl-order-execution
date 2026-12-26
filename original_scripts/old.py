import sys;sys.argv=['x'];import requests,io,zipfile,pandas as pd,numpy as np,time
from concurrent.futures import ThreadPoolExecutor
U='https://data.binance.vision/data/futures/um/monthly/'
def one(a):
    c,m,k=a;u=f'{U}klines/{c}USDT/1h/{c}USDT-1h-{m}.zip' if k=='k' else f'{U}fundingRate/{c}USDT/{c}USDT-fundingRate-{m}.zip'
    for t in range(4):
        try: r=requests.get(u,timeout=60);break
        except Exception: time.sleep(3)
    if r.status_code!=200: return a,None
    z=zipfile.ZipFile(io.BytesIO(r.content));b=z.read(z.namelist()[0]);return a,pd.read_csv(io.BytesIO(b),header=0 if b[:1].isalpha() else None)
J=[(c,str(m),k) for c in('BTC','ETH','SOL') for m in pd.period_range('2020-09','2023-04',freq='M') for k in 'kf'];P={};F={}
with ThreadPoolExecutor(8) as ex:
    for (c,m,k),x in ex.map(one,J):
        if x is None: print('miss',c,m,k);continue
        if k=='k': P.setdefault(c,[]).append(pd.Series(x.iloc[:,1].astype(float).values,index=pd.to_datetime(x.iloc[:,0].values,unit='ms')))
        else: F.setdefault(c,[]).append(pd.Series(x.iloc[:,2].astype(float).values,index=pd.to_datetime(x.iloc[:,0].values,unit='ms').round('h')))
pd.DataFrame({c:pd.concat(v) for c,v in P.items()}).sort_index().to_pickle('/root/d/uni/px_old.pkl');pd.DataFrame({c:pd.concat(v).groupby(level=0).last() for c,v in F.items()}).to_pickle('/root/d/uni/bf_old.pkl')
