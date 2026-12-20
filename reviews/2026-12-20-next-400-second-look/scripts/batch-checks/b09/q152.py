import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from lib import *
tic='152086766'
t,f,s,g=load(tic)
print(len(t), np.unique(s), np.median(np.diff(t))*1440)
for sec in np.unique(s):
    m=s==sec
    print(sec, t[m].min(), t[m].max(), np.unique(g[m]), 'flux med',np.median(f[m]), 'min',f[m].min(),'max',f[m].max())
# print binned LC for sector 69 in 2h bins
for sec in np.unique(s):
    m=s==sec
    tb,yb,nb=binned(t[m],f[m]-1,t[m].min(),t[m].max(),0.125)
    print('sector',sec)
    # print rows of 8 per day
    line=''
    for a,b in zip(tb,yb):
        print(f"{a:9.3f} {b*1e3:7.1f}")
