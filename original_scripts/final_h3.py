# H3, computed once: frozen rule 168/8 on 2025-01..2026-11 without 2025-12
import sys;sys.path.insert(0,'/root/code')
from momsel import *
import requests,io,zipfile,time
from scipy.stats import norm
U='https://data.binance.vision/data/futures/um/monthly/klines/'
def get(c,m):
    r=requests.get(f'{U}{c}USDT/1h/{c}USDT-1h-{m}.zip',timeout=60);r.raise_for_status();z=zipfile.ZipFile(io.BytesIO(r.content));b=z.read(z.namelist()[0]);x=pd.read_csv(io.BytesIO(b),header=0 if b[:1].isalpha() else None);t=x.iloc[:,0].values.astype('i8');t=np.where(t>1e14,t//1000,t);return pd.Series(x.iloc[:,1].astype(float).values,index=pd.to_datetime(t,unit='ms'))
def nw(x):
    n=len(x);l_=int(4*(n/100)**(2/9));e=x-x.mean();v=e@e/n+2*sum((1-j/(l_+1))*(e[j:]@e[:-j])/n for j in range(1,l_+1));return x.mean(),np.sqrt(v/n)
N=pd.DataFrame({c:pd.concat([get(c,m) for m in pd.period_range('2025-01','2026-11',freq='M')]) for c in M});N.to_pickle(D+'px_test.pkl')
P=pd.concat([pd.read_pickle(D+'px.pkl')[M],N]);B=pd.read_pickle(D+'bf.pkl')[M];P,F,R=data(P,B);print('hours',len(N),'missing',N.isna().sum().sum(),'HL funding missing',hl().reindex(N.index).isna().sum().sum())
q=json.load(open('/root/d/final_TEST_p.json'));w=weights(P,168,8);sel=(P.index>='2025-01-01')&(P.index<'2026-12-01')&~((P.index>='2025-12-01')&(P.index<'2026-01-01'));y=sel.sum()/8760;tu=w.diff().abs()[sel].sum()/2/y;out={}
print('round trips/yr',tu.sum().round(1),tu.round(1).to_dict(),'years',round(y,2),'gross %.1f%%'%((w*(R-F)).sum(axis=1)[sel].sum()/y*100),'price part %.1f%%'%((w*R).sum(axis=1)[sel].sum()/y*100))
for nm,c in list(q['cost'].items())+[('R upper',q['cU'])]:
    x=pnl(w,R,F,c)[sel];d=x.groupby(x.index.date).sum();a,b=nw(d.values);out[nm]=(a*365*100,a/b,norm.sf(a/b));print(nm,'net %.2f%%/yr t %.2f one-sided p %.3f'%out[nm],'vol %.0f%%'%(d.std()*365**.5*100),{Y:round(d[[k.year==Y for k in d.index]].sum()*100,1) for Y in(2025,2026)})
p=dict(q['p'],H3=min(1,2*out['R upper'][2]));print('p',p);o=sorted(p,key=p.get);ok=True
for i,h in enumerate(o): ok=ok and p[h]<=.05/(4-i);print(h,'p %.4f vs %.4f'%(p[h],.05/(4-i)),'confirmed' if ok else 'not confirmed')
