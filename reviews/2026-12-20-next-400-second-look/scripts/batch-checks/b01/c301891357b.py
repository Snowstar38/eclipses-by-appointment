import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b01')
from lib import *
import csv, math
sys.argv=['x',str(ROOT),'/tmp/none']
tic='301891357'
t,f,s,g=load(tic)
P=19.3620; Ts=1345.519
res,(tx,ty)=time_all(t,f,s,P,Ts,1.0,0.22,0.08,order=1,mincov=0.5)
L=linfit(res,floor_min=1.0); print('sec line P=%.5f+-%.5f T0=%.4f chi2=%.1f/%d'%(L['P'],L['eP'],L['T0'],L['chi2'],L['dof']), np.round(L['res_min'],1))
Ps=L['P']; 
Tp=1338.329
print('secondary phase after primary:', ((res[1]['tc']-Tp)/Ps))
# orbit check using second_look's functions
import importlib.util
spec=importlib.util.spec_from_file_location('sl','/home/user/work/scripts/second_look.py'); sl=importlib.util.module_from_spec(spec); spec.loader.exec_module(sl)
O={r['tic']:r for r in sl.read(ROOT/'orbits'/'orbit-inputs.csv')}
for P_ in (Ps, 19.361012):
    oc=sl.orbit_check(O[tic],P_,Tp,0.003)
    print('P',P_,{k:(round(v,4) if isinstance(v,float) else v) for k,v in oc.items()})
print('dP sigma', (Ps-19.361012)/math.hypot(0.00764,L['eP']))
