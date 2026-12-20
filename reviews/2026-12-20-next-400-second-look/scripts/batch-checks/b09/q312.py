import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from fitlib import *
tic='312084988'
t,f,s,g=load(tic); seg=s*100+g
for sec in np.unique(s):
    m=s==sec
    print(sec,[ (int(gg), round(t[m&(g==gg)].min(),2), round(t[m&(g==gg)].max(),2)) for gg in np.unique(g[m])], 'mad ppt',round(mad(f[m])*1e3,2))
y=f/runmed(t,f,seg,1.5)-1
sig=mad(y); print('sig',sig*1e3)
T0=2809.89741; P=14.4992272
tc=T0+49*P; print('event',tc)
tb,yb,nb=binned(t,y,tc-1.0,tc+1.0,1/24)
print('  '+' '.join(f'{(a-tc)*24:5.0f}' for a in tb)); print('  '+' '.join(f'{b*1e3:6.1f}' for b in yb)); print('  '+' '.join(f'{b:6d}' for b in nb))
tb,yb,nb=binned(t,f-1,tc-1.0,tc+1.0,1/24)
print('raw '+' '.join(f'{b*1e3:6.1f}' for b in yb))
# 4h dips overall, per sector scatter-normalised
import subprocess
