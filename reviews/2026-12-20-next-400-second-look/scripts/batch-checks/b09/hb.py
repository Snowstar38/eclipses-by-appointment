import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from fitlib import *
tic=sys.argv[1]; P=float(sys.argv[2]); T0=float(sys.argv[3]); nb=int(sys.argv[4]) if len(sys.argv)>4 else 40
width=float(sys.argv[5]) if len(sys.argv)>5 else None
t,f,s,g=load(tic); seg=s*100+g
# gentle detrend: per-segment linear/quadratic only (keeps orbital shape)
y=np.zeros_like(f)
for sid in np.unique(seg):
    i=np.where(seg==sid)[0]
    if width:
        y[i]=f[i]/runmed(t[i],f[i],seg[i],width)-1
    else:
        x=t[i]-t[i].mean()
        deg=2 if np.ptp(x)>2*P else (1 if np.ptp(x)>0.8*P else 0)
        c=np.polyfit(x,f[i],deg)
        # robust refit
        r=f[i]-np.polyval(c,x); ok=np.abs(r)<4*mad(r)
        c=np.polyfit(x[ok],f[i][ok],deg)
        y[i]=f[i]/np.polyval(c,x)-1
ph=((t-T0)/P)%1
print('phase bins centre:',' '.join(f'{(k+0.5)/nb:5.2f}' for k in range(nb)))
for sec in list(np.unique(s))+['all']:
    m=(s==sec) if sec!='all' else np.ones(len(t),bool)
    m&=np.abs(y)<0.2
    idx=(ph[m]*nb).astype(int)%nb
    prof=[np.median(y[m][idx==k])*1e3 if (idx==k).sum()>3 else np.nan for k in range(nb)]
    print(f'{str(sec):>4} '+' '.join(f'{v:5.1f}' for v in prof))
