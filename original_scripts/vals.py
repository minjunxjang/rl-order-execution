from rlib import *
O='/root/r/out/';T1=pd.read_csv(O+'t1_raw.csv');T2=pd.read_csv(O+'t2_raw.csv');T3=pd.read_csv(O+'t3_raw.csv');SE=pd.read_csv(O+'st_exec.csv');SF=pd.read_csv(O+'st_fund.csv');RB=pd.read_csv(O+'rob_raw.csv');BJ=json.load(open(O+'b_raw.json'));SN=pd.read_csv(O+'st_new.csv');NC=pd.read_csv(O+'new_coin.csv');NR=json.load(open(O+'new_raw.json'));OP=pd.read_csv(O+'opp_raw.csv');QT=pd.read_csv(O+'quarter_raw.csv')
def g(T,**k): x=T.loc[np.logical_and.reduce([T[a]==b for a,b in k.items()])];assert len(x)==1,(k,len(x));return x.iloc[0]
P4=('Market','Limit','Rule','RL');P3=('Market','Limit','Rule');KO=dict(Market='시장가',Limit='지정가',Rule='단순 규칙',RL='강화학습')
e=lambda d,p,c,f='.2f':format(g(T1,latency_ms=d,policy=p)[c],f)
a=lambda d,p,c,f='.2f',b='equity':format(g(T2,latency_ms=d,policy=p,basis_of_return=b)[c],f)
v=lambda d,p,c,f='.2f':format(g(T3,latency_ms=d,comparison=f'RL vs {p}')[c],f)
s=lambda d,p,c,f='.2f':format(g(SE,family='Execution cost',latency_ms=d,comparison=f'{p} - RL')[c],f)
n=lambda d,p,c,f='.2f':format(g(SN,latency_ms=d,comparison=f'{p} - RL')[c],f)
nc=lambda d,co,p,c,f='.2f':format(g(NC,latency_ms=d,coin=co,comparison=f'{p} - RL')[c],f)
r=lambda gr,ca,d,c,f='.2f':format(g(RB,group=gr,case=ca,latency_ms=d)[c],f)
sp=lambda d,p,k,f:format(BJ[f'B_sampled_{d}'][p][k],f)
def pv(x): x=float(x);return '0.0001 미만' if x<1e-4 else f'{x:.4f}'
def row(*c): return '| '+' | '.join(str(x) for x in c)+' |'
def table(h,R): return '\n'.join([row(*h),row(*['---']*len(h))]+[row(*x) for x in R])
