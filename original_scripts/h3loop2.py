# funding strategy recomputed with explicit cash flows, trade by trade, without the shared code
import json,glob,numpy as np,pandas as pd
R='/root/d/raw/';S=json.load(open('/root/j/fund_rule.json'));q=json.load(open('/root/j/out/final_test.json'));H=3600000;tot={}
rf=pd.read_csv(R+'DTB3.csv');rf.columns=['d','r'];rf['r']=pd.to_numeric(rf.r,errors='coerce');rf=rf.dropna();rd=pd.to_datetime(rf.d).astype('datetime64[ms]').astype('int64').values;rv=rf.r.values/100
for c in('BTC','ETH','SOL'):
    f={round(x['time']/H):float(x['fundingRate']) for x in json.load(open(R+f'funding_{c}.json'))};k={x['t']//H:(float(x['o']),float(x['h'])) for x in json.load(open(R+f'candle_8h_{c}.json'))};s={}
    for p in glob.glob(R+f'{c}USDT-1h-202[456]-*.csv'):
        for l in open(p):
            v=l.split(',')
            if v[0].isdigit(): t=int(v[0]);t=t//1000 if t>1e14 else t;s[t//H]=float(v[1])
    t0=int(pd.Timestamp('2025-01-01').timestamp()*1000)//H;t1=int(pd.Timestamp('2026-11-30 16:00').timestamp()*1000)//H;pos=False;pnl=0;liq=0;cost=q['cost']['R'][c]*1e-4/2;mu,lam=S[c]['mu'],{'BTC':.0125,'ETH':.02,'SOL':.025}[c];n=0;e=None
    for t in range(t0,t1,8):
        m=pd.Timestamp(t*H,unit='ms');use=(m.year,m.month) not in((2025,12),(2026,7));z=sum(f.get(h,0) for h in range(t-23,t+1))/3;new=(z>S[c]['a']) if not pos else not (z<S[c]['b'])
        if new!=pos:
            if use: pnl-=cost;n+=1
            if new: e=k[t][0]
            pos=new
        if pos:
            fund=0;last=s[t]
            for h in range(t+1,t+9): last=s.get(h,last);fund+=f.get(h,0)*last
            F0,F1,S0,S1=k[t][0],k[t+8][0],s[t],s[t+8];r=rv[np.searchsorted(rd,t*H,'right')-1]
            y=(fund-(F1-F0)+(S1-S0))/S0-r*8/8760*((1+mu)*e-(F0-S0))/S0
            if use: pnl+=y
            if k[t][1]>=e*(1+mu)/(1+lam): liq+=1
    if pos: pnl-=cost
    tot[c]=pnl;print(c,'net over the test %.4f%%'%(pnl*100),'half trades',n,'liquidations',liq)
yr=1910/1095;print('three coins %.3f%%/yr'%(np.mean(list(tot.values()))/yr*100))
