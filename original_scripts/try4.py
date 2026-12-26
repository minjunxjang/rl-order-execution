import sys;sys.path.insert(0,'/root/code')
from try3 import *
B2=[(1,1),(2,2),(3,4),(5,7),(8,12),(13,20),(21,40),(41,100),(101,4000)]
G={'own':([],['frac','dist','logc','qxbehind']),'cnt':(['cnt'],[]),'dep5':(['dep5'],[]),'flow':(['flow1','flow5'],[]),'pret':(['pret1','pret5'],[]),'sret':(['sret1','sret5'],[]),'bas':(['bas60','bas600','bas3600'],[]),'sflow':(['sflow1','sflow5'],[]),'size':(['lown','lopp'],[]),'spr_vol':(['spr','vol60'],[]),'noise':(['noise'],[])}
def job4(a):
    nm,mk,own,n,H,d=a;NP=cfg(mk,own);TH=train2(K,NP,n=n,H=H,d=d,BL=B2 if H>60 else BL);return a,NP,TH
if __name__=='__main__':
    K=load(list(range(1,13)));ok=K['ok'].copy();K['ok']=ok&(np.arange(K['N'])<10*86400)
    J=[(f'H{h}',ALL,OWN,600000,h,500.) for h in(600,240,480,120)]
    J+=[('base',['imb'],['logq'],600000,240,500.)]+[('base+'+g,['imb']+m,['logq']+o,600000,240,500.) for g,(m,o) in G.items()]
    J+=[('all-'+g,[x for x in ALL if x not in m],[x for x in OWN if x not in o],600000,240,500.) for g,(m,o) in G.items() if g!='noise']
    s0=None
    with mp.Pool(2) as P:
        for a,NP,TH in P.imap(job4,J,chunksize=1):
            nm,mk,own,nn,H,d=a;cfg(mk,own);np.save(f'/root/d/th4_{nm}.npy',TH);K['ok']=ok;s=starts(K,10,600);K['ok']=ok&(np.arange(K['N'])<10*86400);day=s//86400;out=[]
            for lab,q in(('val',s[day>=10]),('cross',s[day<10])):
                S=np.concatenate([q,q]);A=np.repeat([1,0],len(q));n=len(q);b=run(1,S,A,H,d)[0];b=b[:n]+b[n:]
                c,k,m=evalp(TH.mean(0),S,A,H,d) if lab=='val' else cross(TH,S,A,H,d);x=c[:n]+c[n:];D=summ(x,b,q//3600);out.append('%s B %.3f RL %.3f d %.3f (%.3f) mk %.2f w %.0f'%(lab,b.mean(),x.mean(),*D,m.mean(),k.mean()))
            print(nm,NP,' | '.join(out),flush=True)
