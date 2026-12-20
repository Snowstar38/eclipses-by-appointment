import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from fitlib import *
from orb import orow, conj
tic=sys.argv[1]; dur=float(sys.argv[2])/24
r=orow(tic)
P=float(r['period']); eP=float(r['period_error']); e=float(r['eccentricity']); om=np.deg2rad(float(r['arg_periastron'])); Tp=float(r['t_periastron'])+936.875
t,f,s,g=load(tic); seg=s*100+g
y=f/runmed(t,f,seg,max(3*dur,1.0))-1
sig=mad(y)
print('P',P,eP,'e',e,'omega',float(r['arg_periastron']),'sig ppt',sig*1e3)
for sd in 'AB':
    c=conj(P,e,om,Tp,sd)
    n0=int(np.floor((t.min()-c)/P)); n1=int(np.ceil((t.max()-c)/P))
    for n in range(n0,n1+1):
        tc=c+n*P; unc=math.hypot(abs(n)*eP,0.03*P)
        m=np.abs(t-tc)<unc+dur
        if m.sum()<10: continue
        # scan for the deepest dur-long mean within window
        tt=t[m]; yy=y[m]
        best=(0,None)
        for t0 in np.arange(tc-unc,tc+unc,dur/4):
            mm=np.abs(tt-t0)<dur/2
            if mm.sum()>=max(3,0.5*dur/np.median(np.diff(t))):
                v=yy[mm].mean(); z=v/(sig/math.sqrt(mm.sum()))
                if z<best[0]: best=(z,t0,v)
        frac=m.sum()*np.median(np.diff(t))/(2*(unc+dur))
        print(f'conj {sd} n={n} t={tc:.2f}+-{unc:.2f} s{int(np.bincount(s[m]).argmax())} window coverage {frac:.2f}: deepest {dur*24:.1f}h box z={best[0]:.1f}'+(f' at {best[1]:.3f} mean {best[2]*1e3:.2f} ppt' if best[1] else ''))
