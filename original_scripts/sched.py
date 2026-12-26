# December 2025 only (already used): is it better to keep the first rule or to retrain on the last ten days?
import sys;sys.path.insert(0,'/root/code')
from roll import *
CO=sys.argv[1];W=[(11,15),(16,20),(21,25),(26,31)]
import roll
for a,b in W:
    o,r=roll.block(CO,'dec',list(range(a-10,a)),list(range(a,b+1)),delays=(500.,),seeds=(1,),tag='dec10')
    x=(o['B500']-o['R500']).mean();line=f'{CO} {a}-{b} last10: B-R {x:.3f} C-R {(o["C500"]-o["R500"]).mean():.3f} A {o["A500"].mean():.2f} B {o["B500"].mean():.2f} R {o["R500"].mean():.2f}'
    if a>11:
        th=np.load(f'/root/j/pol/dec10_{CO}_11_500_1.npy');cfg(ALL,OWN);s=o['s'];S=np.concatenate([s,s]);A=np.repeat([1,0],len(s));c=evalp(th,S,A,H,500.)[0];c=c[:len(s)]+c[len(s):];line+=f' | first-ten-days rule: B-R {(o["B500"]-c).mean():.3f}'
        np.savez(f'/root/j/out/decfix_{CO}_{a}.npz',R=c,B=o['B500'],day=o['day'])
    print(line,flush=True)
