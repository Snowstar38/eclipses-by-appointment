import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from fitlib import *
tic=sys.argv[1]; step=float(sys.argv[2])/24; secs=[int(x) for x in sys.argv[3:]]
t,f,s,g=load(tic)
for sec in (secs or np.unique(s)):
    m=s==sec
    tb,yb,nb=binned(t[m],f[m]-1,t[m].min(),t[m].max(),step)
    print('sector',sec,'start',round(t[m].min(),3),'step h',step*24)
    lo,hi=np.percentile(yb,2),np.percentile(yb,98)
    print(spark(yb,lo,hi), f'  range {lo*1e3:.1f}..{hi*1e3:.1f} ppt')
