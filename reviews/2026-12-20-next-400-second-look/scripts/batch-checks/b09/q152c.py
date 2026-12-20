import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from fitlib import *
t,y,s,ok=np.load('/home/user/work/agent_out/b09/152_y.npy'); s=s.astype(int); ok=ok>0.5
t,y,s=t[ok],y[ok],s[ok]
PA=2.5138705; TA=3192.00548
PB=6.3322; TB=3193.1477
# A template per sector from data away from B
phA=wrap((t-TA)/PA); phB=wrap((t-TB)/PB)
mB=(np.abs(phB)<0.03)|(np.abs(wrap(phB-0.507))<0.025)
yA=np.zeros_like(y)
for sec in np.unique(s):
    m=(s==sec)&~mB&(np.abs(phA)<0.06)
    edges=np.linspace(-0.06,0.06,49)
    idx=np.digitize(phA[m],edges)-1
    cen=0.5*(edges[1:]+edges[:-1])
    prof=np.array([np.median(y[m][idx==k]) if (idx==k).sum()>2 else np.nan for k in range(48)])
    good=np.isfinite(prof)
    # baseline
    base=np.nanmedian(prof[np.abs(cen)>0.04])
    prof=prof-base
    prof[np.abs(cen)>0.035]=0
    mm=(s==sec)&(np.abs(phA)<0.06)
    yA[mm]=np.interp(phA[mm],cen[good],prof[good])
r=y-yA
sig=mad(r[~mB&(np.abs(phA)>0.05)])
print('sig',sig*1e3)
# B events
n0=int(np.floor((t.min()-TB)/PB))-1; n1=int(np.ceil((t.max()-TB)/PB))+1
resB=[]
for kind,off,T14s in (('prim',0.0,np.array([3.0,3.4,3.8,4.2,4.6,5.0])/24),('sec',0.507*PB,np.array([2.4,2.8,3.2,3.6,4.0])/24)):
    for n in range(n0,n1+1):
        tc0=TB+n*PB+off
        m=np.abs(t-tc0)<0.25
        if m.sum()<12: continue
        cov=(np.abs(t-tc0)<0.08).sum()
        if cov<6: continue
        e=fit_event(t,r,tc0,T14s,[0.05,0.2,0.35,0.5],0.3,0.06,step=1/1440,sig=sig)
        if e is None: continue
        sec=int(np.bincount(s[m]).argmax())
        # overlap with A?
        ovA=abs(wrap((e['tc']-TA)/PA))*PA*24
        print(f"B {kind} n={n:5d} s{sec} tc={e['tc']:.5f}+-{e['et']*1440:5.2f}min depth {e['depth']*1e3:6.2f}+-{e['edepth']*1e3:4.2f} T14 {e['T14']*24:.1f}h fin {e['fin']} nin {e['nin']} edge {e['edge']} hoursFromA {ovA:6.1f}")
        resB.append((kind,n,sec,e['tc'],e['et'],e['depth'],e['edepth'],ovA,e['edge'],e['T14']))
import pickle
pickle.dump(resB,open('/home/user/work/agent_out/b09/152_B.pkl','wb'))
np.save('/home/user/work/agent_out/b09/152_r.npy',np.vstack([t,r,s,yA]))
