import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from fitlib import *
tic=sys.argv[1]; P=float(sys.argv[2]); T0=float(sys.argv[3]); T14=float(sys.argv[4])/24; fin=float(sys.argv[5])
t,f,s,g=load(tic); seg=s*100+g
y=f/runmed(t,f,seg,max(1.0,3.5*T14))-1
y-=np.median(y)
def depth_at(phase0):
    x=wrap((t-T0)/P-phase0)*P
    m=np.abs(x)<3*T14
    mod=trap(x[m],T14,fin); mod=mod-mod.mean()
    yy=y[m]-y[m].mean()
    return -(mod*yy).sum()/(mod*mod).sum() if False else (mod*(-yy)).sum()/(mod*mod).sum()
d0=depth_at(0.0)
rng=np.random.default_rng(1)
ph=np.arange(0.03,0.97,0.004)
ds=np.array([depth_at(p) for p in ph])
print(f'depth at phase 0: {d0*1e3:.2f} ppt; elsewhere: median {np.median(ds)*1e3:.2f}, MAD-sigma {mad(ds)*1e3:.2f}, min {ds.min()*1e3:.2f} max {ds.max()*1e3:.2f}; z = {(d0-np.median(ds))/mad(ds):.1f}; n phases {len(ph)}; rank of max elsewhere vs d0: {(ds>=d0).sum()}')
# per sector
for sec in np.unique(s):
    m0=s==sec
    x=wrap((t[m0]-T0)/P)*P
    m=np.abs(x)<3*T14
    if m.sum()<10: continue
    mod=trap(x[m],T14,fin); mod=mod-mod.mean(); yy=y[m0][m]-y[m0][m].mean()
    d=(mod*(-yy)).sum()/(mod*mod).sum(); e=mad(y[m0])/math.sqrt((mod*mod).sum())
    print(f'  s{sec}: depth {d*1e3:.2f}+-{e*1e3:.2f} ppt ({d/e:.1f} sig)')
