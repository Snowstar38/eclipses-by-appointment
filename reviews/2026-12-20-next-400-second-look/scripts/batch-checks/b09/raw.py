import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from fitlib import *
tic=sys.argv[1]; tc=float(sys.argv[2]); half=float(sys.argv[3]); step=float(sys.argv[4])/24
t,f,s,g=load(tic)
m=np.abs(t-tc)<half
segs=[(int(a),int(b)) for a,b in sorted(set(zip(s[m],g[m])))]
for a,b in segs:
    mm=(s==a)&(g==b); print('segment',a,b,round(t[mm].min(),3),round(t[mm].max(),3))
tb,yb,nb=binned(t,f-1,tc-half,tc+half,step)
print('t:   '+' '.join(f'{a-tc:6.2f}' for a in tb))
print('raw: '+' '.join(f'{b*1e3:6.1f}' for b in yb))
