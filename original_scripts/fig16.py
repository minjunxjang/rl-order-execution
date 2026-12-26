import sys;sys.argv=['x']
exec(open('/root/code/figs.py').read().split("T1=pd.read_csv(O+'t1_raw.csv')")[0])
N=pd.read_csv(O+'new_coin.csv');S=pd.read_csv(O+'st_exec.csv');S=S[S.family=='Execution cost by coin'].copy();S['coin']=S.comparison.str.split(', ').str[1];S['comparison']=S.comparison.str.split(', ').str[0];A=pd.concat([S[['latency_ms','coin','comparison','mean','lo','hi']],N[['latency_ms','coin','comparison','mean','lo','hi']]]);cs=['BTC','ETH','SOL','XRP','ZEC','NEAR','WLD','PUMP']
f,ax=plt.subplots(1,2,figsize=(10,3.9),sharey=True,gridspec_kw=dict(wspace=.08))
for a,p_ in zip(ax,('Limit','Rule')):
    for i,c in enumerate(cs):
        for j,d in enumerate((500,900)):
            z=A[(A.coin==c)&(A.latency_ms==d)&(A.comparison==f'{p_} - RL')].iloc[0];y=-i-(.17 if j else -.17);a.plot([z.lo,z.hi],[y,y],color=COL['RL'],lw=2.2,solid_capstyle='butt',alpha=1 if j==0 else .55);a.plot(z['mean'],y,'o' if j==0 else 'D',ms=5.5,color=COL['RL'],alpha=1 if j==0 else .55)
    a.axvline(0,color='#52514e',lw=1);a.axhline(-2.5,color='#b5b4af',lw=.9,ls=(0,(4,3)));a.set_title(f'{p_} minus RL');a.set_xlabel('bp per round trip, 95% CI');a.grid(axis='y',visible=False)
ax[0].set_yticks([-i for i in range(8)],cs);ax[1].annotate('Test coins',(ax[1].get_xlim()[1],-1),ha='right',fontsize=9,color='#5f5e5a');ax[1].annotate('New coins,\nfirst use',(ax[1].get_xlim()[1],-6.9),ha='right',fontsize=9,color='#5f5e5a')
ax[0].legend(handles=[plt.Line2D([],[],marker='o',color=COL['RL'],label='500 ms'),plt.Line2D([],[],marker='D',color=COL['RL'],alpha=.55,label='900 ms')],loc='lower right',fontsize=9);save(f,'figure_16_new_coins')
