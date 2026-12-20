import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from fitlib import *
tic=sys.argv[1]
m=mine(tic)
print('P',m['P'],'T0',m['T0'],'n extra',m['n_extra_dips'])
t,f,s,g=load(tic); seg=s*100+g
for d in sorted(m['extra_dips'],key=lambda d:d['t']):
    tc=d['t']; half=max(3*d['dur_h']/24,0.4)
    mm=np.abs(t-tc)<half
    sg=sorted(set(zip(s[mm].tolist(),g[mm].tolist())))
    ed=[]
    for a,b in sg:
        q=(s==a)&(g==b); ed.append((round(t[q].min(),2),round(t[q].max(),2)))
    step=max(d['dur_h']/4,0.5)/24
    tb,yb,nb=binned(t,f-1,tc-half,tc+half,step)
    print(f"dip t={tc} s{d['sector']} {d['depth_ppt']}ppt {d['dur_h']}h z={d['z']} phase {d['phase']} segs {ed}")
    print('    h:  '+' '.join(f'{(a-tc)*24:6.1f}' for a in tb))
    print('    raw:'+' '.join(f'{b*1e3:6.1f}' for b in yb))
