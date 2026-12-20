import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from fitlib import *
t,y,s,ok=np.load('/home/user/work/agent_out/b09/152_y.npy'); s=s.astype(int); ok=ok>0.5
t,y,s=t[ok],y[ok],s[ok]
PA=2.5138705; TA=3192.00548
PB=6.3322008; TB=3193.14769
sig=1.23e-3
n0=int(np.floor((t.min()-TA)/PA))-1; n1=int(np.ceil((t.max()-TA)/PA))+1
R=[]
for n in range(n0,n1+1):
    tc0=TA+n*PA
    m=np.abs(t-tc0)<0.2
    if m.sum()<10 or (np.abs(t-tc0)<0.045).sum()<4: continue
    dB=abs(wrap((tc0-TB)/PB))*PB*24; dB2=abs(wrap((tc0-TB)/PB-0.508))*PB*24
    if dB<6 or dB2<5: 
        continue
    e=fit_event(t,y,tc0,np.array([1.9,2.1,2.3,2.5])/24,[0.05,0.2],0.2,0.02,step=0.25/1440,sig=sig)
    sec=int(np.bincount(s[m]).argmax())
    R.append((n,sec,e['tc'],e['et'],e['depth'],e['edepth'],e['nin']))
n=np.array([r[0] for r in R],float); tc=np.array([r[2] for r in R]); et=np.array([max(r[3],0.3/1440) for r in R]); sec=np.array([r[1] for r in R])
A=np.vstack([np.ones(len(n)),n]).T; w=1/et**2
cov=np.linalg.inv(A.T@(A*w[:,None])); c=cov@(A.T@(w*tc))
res=(tc-A@c)*1440
print('A ephem T0',c[0],'P',c[1],'+-',math.sqrt(cov[1,1]),'chi2',(w*(tc-A@c)**2).sum(),'dof',len(n)-2)
for r_,rr,e in zip(R,res,et):
    print(f"n={r_[0]:5d} s{r_[1]} O-C {rr:6.2f}+-{e*1440:.2f} depth {r_[4]*1e3:.2f}+-{r_[5]*1e3:.2f} nin {r_[6]}")
for sc in np.unique(sec):
    m=sec==sc
    ww=w[m]
    mean=(ww*res[m]).sum()/ww.sum(); em=1/math.sqrt(ww.sum())*1440
    # local slope
    if m.sum()>=3:
        AA=np.vstack([np.ones(m.sum()),n[m]-n[m].mean()]).T
        cv=np.linalg.inv(AA.T@(AA*ww[:,None])); cc=cv@(AA.T@(ww*(tc[m]-A[m]@c)))
        print(f"s{sc}: mean O-C {mean:6.2f}+-{em:.2f} min; local slope {cc[1]*1440:6.3f}+-{math.sqrt(cv[1,1])*1440:.3f} min/cycle; depth {np.mean([r[4] for r,mm in zip(R,m) if mm])*1e3:.2f}; n={m.sum()}")
