import sys, io, contextlib; sys.path.insert(0,'/home/user/work/agent_scripts/b01')
from lib import *
import warnings; warnings.simplefilter('ignore')
tics=sys.argv[1:]
for tic in tics:
    t,f,s,g=load(tic); m=mine(tic); P=m['P']; T0=m['T0']; sec=m.get('secondary')
    if not sec: continue
    T14=m['T14_h']/24; T2=sec['T14_h']/24
    out=[]
    for ph,w in ((0.0,T14),(sec['phase'],T2)):
        half=max(3*w,0.4); inner=0.62*w; dmax=max(0.25*w,0.02)
        res,_=time_all(t,f,s,P,T0+ph*P,half,inner,dmax,verbose=False)
        good=[r for r in res if np.isfinite(r['et_min']) and 0.6<r['amp']<1.5 and r['et_min']<20]
        if len(good)<3: out.append(None); continue
        L=linfit(good); sc=max(L['chi2']/max(L['dof'],1),1)**0.5
        bys={}
        for r,rr,e in zip(good,L['res_min'],L['e_min']): bys.setdefault(r['sector'],[]).append((rr,e))
        out.append((L['P'],L['eP']*sc,L['chi2'],L['dof'],len(good),' '.join(f"s{k}:{np.average([a for a,b in v],weights=[1/b**2 for a,b in v]):+.1f}" for k,v in sorted(bys.items()))))
    if out[0] and out[1]:
        dP=out[1][0]-out[0][0]; e=math.hypot(out[0][1],out[1][1])
        print(f"{tic} sec ph {sec['phase']:.4f}: Ppri={out[0][0]:.7f}+-{out[0][1]:.7f} (chi2 {out[0][2]:.0f}/{out[0][3]}, n={out[0][4]}) Psec={out[1][0]:.7f}+-{out[1][1]:.7f} (chi2 {out[1][2]:.0f}/{out[1][3]}, n={out[1][4]}) dP={dP*86400:+.2f}+-{e*86400:.2f} s ({dP/e:+.1f} sigma)")
        print('    pri O-C:',out[0][5]); print('    sec O-C:',out[1][5])
    else: print(tic,'insufficient',[o is not None for o in out])
