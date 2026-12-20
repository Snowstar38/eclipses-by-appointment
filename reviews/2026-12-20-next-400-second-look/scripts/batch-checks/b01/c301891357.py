import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b01')
from lib import *
import importlib.util, csv
tic='301891357'
t,f,s,g=load(tic)
P=19.3620; Ts=1345.519
res,(tx,ty)=time_all(t,f,s,P,Ts,1.0,0.22,0.08,order=1,mincov=0.5)
print('template:',' '.join(f"{a*24:+.1f}:{b*1e3:.1f}" for a,b in zip(tx,ty) if abs(a)<0.3))
L=linfit(res); print(L['P'],L['eP'],L['T0'],L['eT'],L['chi2'],L['dof'],L['res_min'])
show(t,f,1338.324,0.6,binmin=30,label='primary s1')
# primary mid-time estimate: ingress half-depth time + half of T14 from template? print raw
m=(t>1337.9)&(t<1338.5)
base=np.median(f[(t>1337.0)&(t<1338.0)])
print(' '.join(f"{x:.4f}:{(y/base-1)*1e3:.0f}" for x,y in zip(t[m],f[m])))
# orbit check
with open(ROOT/'orbits'/'orbit-inputs.csv',encoding='utf-8-sig') as fh:
    O={r['tic']:r for r in csv.DictReader(fh)}
o=O[tic]; print({k:o[k] for k in ('period','period_error','eccentricity','arg_periastron','t_periastron','t_periastron_error','solution')})
