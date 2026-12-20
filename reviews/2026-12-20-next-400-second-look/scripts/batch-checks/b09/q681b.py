import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from fitlib import *
tic='68156849'
t,f,s,g=load(tic); seg=s*100+g
P=5.0537357; T0=2903.68331
ph=wrap((t-T0)/P)
ecl=(np.abs(ph)<0.03)|(np.abs(wrap(ph-0.5))<0.03)
for sec in np.unique(s):
    m=(s==sec)
    tb,yb,nb=binned(t[m&~ecl],f[m&~ecl]-1,t[m].min(),t[m].max(),2/24)
    print('sector',sec,'start',round(t[m].min(),3),' 2h bins, eclipses removed; ppt')
    # print as rows per day
    d0=np.floor(tb[0])
    for day in np.arange(d0,tb[-1]+1):
        mm=(tb>=day)&(tb<day+1)
        if mm.any(): print(f'  {day:7.0f} '+' '.join(f'{v*1e3:5.1f}' for v in yb[mm]))
