# training period only (2023-04 .. 2024-12): Binance perpetual 1h candles + funding and Hyperliquid funding for a fixed list of coins
import requests,io,zipfile,json,time,os,pandas as pd,numpy as np
from concurrent.futures import ThreadPoolExecutor
D='/root/d/uni/';os.makedirs(D,exist_ok=True);U='https://data.binance.vision/data/futures/um/monthly/'
C='BTC ETH SOL BNB XRP DOGE ADA AVAX LINK LTC DOT ATOM ARB OP MATIC APT SUI INJ LDO AAVE CRV DYDX FIL NEAR UNI BCH FTM'.split()
def one(a):
    c,m,k=a;u=f'{U}klines/{c}USDT/1h/{c}USDT-1h-{m}.zip' if k=='k' else f'{U}fundingRate/{c}USDT/{c}USDT-fundingRate-{m}.zip'
    for t in range(4):
        try: r=requests.get(u,timeout=60);break
        except Exception: time.sleep(3)
    if r.status_code!=200: return a,None
    z=zipfile.ZipFile(io.BytesIO(r.content));b=z.read(z.namelist()[0]);x=pd.read_csv(io.BytesIO(b),header=0 if b[:1].isalpha() else None);return a,x
J=[(c,str(m),k) for c in C for m in pd.period_range('2023-04','2024-12',freq='M') for k in 'kf']
P={};Q={};F={};miss=[]
with ThreadPoolExecutor(8) as ex:
    for (c,m,k),x in ex.map(one,J):
        if x is None: miss.append((c,m,k));continue
        if k=='k': t=pd.to_datetime(x.iloc[:,0].values,unit='ms');P.setdefault(c,[]).append(pd.Series(x.iloc[:,1].astype(float).values,index=t));Q.setdefault(c,[]).append(pd.Series(x.iloc[:,7].astype(float).values,index=t))
        else: F.setdefault(c,[]).append(pd.Series(x.iloc[:,2].astype(float).values,index=pd.to_datetime(x.iloc[:,0].values,unit='ms').round('h')))
f=lambda d:pd.DataFrame({c:pd.concat(v) for c,v in d.items()}).sort_index()
f(P).to_pickle(D+'px.pkl');f(Q).to_pickle(D+'qv.pkl');f({c:[pd.concat(v).groupby(level=0).last()] for c,v in F.items()}).to_pickle(D+'bf.pkl');print('missing',miss)
H={};end=int(pd.Timestamp('2025-01-01',tz='UTC').timestamp()*1000)
for c in C:
    out=[];s=int(pd.Timestamp('2023-05-12',tz='UTC').timestamp()*1000)
    while s<end:
        for t in range(6):
            r=requests.post('https://api.hyperliquid.xyz/info',json={'type':'fundingHistory','coin':c,'startTime':s,'endTime':end-1},timeout=30)
            if r.status_code==200: break
            time.sleep(3*(t+1))
        r=r.json()
        if not r: break
        out+=r;s=r[-1]['time']+1;time.sleep(.25)
    if out: x=pd.DataFrame(out);H[c]=pd.Series(x.fundingRate.astype(float).values,index=pd.to_datetime(x.time,unit='ms').dt.round('h')).groupby(level=0).last()
    print(c,len(out),end=' ',flush=True)
pd.DataFrame(H).to_pickle(D+'hf.pkl');print('DONE')
