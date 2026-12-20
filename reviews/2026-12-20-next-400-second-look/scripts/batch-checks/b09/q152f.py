import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from fitlib import *
t0,f0,s0,g0=load('152086766')
bad=f0>1.05
print('outliers:',[(round(a,4),round(b,3)) for a,b in zip(t0[bad],f0[bad])])
t,r,s,yA=np.load('/home/user/work/agent_out/b09/152_r.npy'); s=s.astype(int)
PB=6.3322008; TB=3193.14769
for n,lab in ((-173,'s29'),(-171,'s29'),(0,'s69'),(2,'s69'),(114,'s96'),(116,'s96')):
    tc=TB+n*PB
    tb,yb,nb=binned(t,r,tc-0.3,tc+0.3,1/48)
    print(lab,n,'tc',round(tc,4))
    print('   hours:',' '.join(f'{(a-tc)*24:5.1f}' for a in tb))
    print('   ppt:  ',' '.join(f'{b*1e3:5.1f}' for b in yb))
# raw (not A-subtracted) flux around s96 events, to make sure
for n in (114,116):
    tc=TB+n*PB
    tb,yb,nb=binned(t0,f0-1,tc-0.5,tc+0.5,1/24)
    print('raw s96',n,' '.join(f'{b*1e3:5.1f}' for b in yb))
# segments in s96
m=s0==96
print('s96 segs',[(gg,round(t0[m&(g0==gg)].min(),3),round(t0[m&(g0==gg)].max(),3)) for gg in np.unique(g0[m])])
