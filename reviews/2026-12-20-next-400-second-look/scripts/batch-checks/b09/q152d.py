import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from fitlib import *
import pickle
resB=pickle.load(open('/home/user/work/agent_out/b09/152_B.pkl','rb'))
P=[r for r in resB if r[0]=='prim']
n=np.array([r[1] for r in P],float); tc=np.array([r[3] for r in P]); et=np.array([max(r[4],0.7/1440) for r in P]); ov=np.array([r[7] for r in P])
use=ov>3
A=np.vstack([np.ones(use.sum()),n[use]]).T
w=1/et[use]**2
cov=np.linalg.inv(A.T@(A*w[:,None])); c=cov@(A.T@(w*tc[use]))
print('B ephemeris T0',c[0],'P',c[1],'+-',math.sqrt(cov[1,1]))
for r_,nn,tt,e,o in zip(P,n,tc,et,ov):
    print(f"n={int(nn):5d} s{r_[2]} O-C {(tt-c[0]-c[1]*nn)*1440:7.2f} +- {e*1440:.2f} min  depth {r_[5]*1e3:.1f} fromA {o:.1f}h")
S=[r for r in resB if r[0]=='sec' and not r[8]]
for r_ in S:
    ph=((r_[3]-c[0])/c[1])%1
    print(f"sec n={r_[1]} s{r_[2]} phase {ph:.4f} +- {r_[4]/c[1]:.4f} depth {r_[5]*1e3:.2f}")
# per-sector local period of B
for sec in (29,69):
    m=np.array([r[2]==sec for r in P])&use
    if m.sum()>=2:
        pp=np.polyfit(n[m],tc[m],1); print('sector',sec,'local P_B',pp[0])
