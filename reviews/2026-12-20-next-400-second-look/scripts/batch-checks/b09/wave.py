import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from fitlib import *
for tic in sys.argv[1:]:
    m=mine(tic); P=m['P']; T0=m['T0']
    t,f,s,g=load(tic); seg=s*100+g
    y=f/runmed(t,f,seg,max(2.0,1.5*P))-1
    ok=np.abs(y-np.median(y))<6*mad(y)
    ph=((t-T0)/P)%1
    print(f'=== {tic} P={P:.5f} sectors {sorted(set(s.tolist()))}')
    # per sector 25-bin fold to see stability of shape
    for sec in np.unique(s):
        mm=ok&(s==sec); idx=(ph[mm]*25).astype(int)%25
        prof=[np.median(y[mm][idx==k])*1e3 if (idx==k).sum()>3 else np.nan for k in range(25)]
        print(f'  s{sec:3d} '+' '.join(f'{v:5.1f}' for v in prof))
    # all: 100-bin fold, 5-harmonic fit residual
    nb=100; idx=(ph[ok]*nb).astype(int)%nb
    prof=np.array([np.median(y[ok][idx==k]) for k in range(nb)])
    x=(np.arange(nb)+0.5)/nb
    cols=[np.ones(nb)]
    for k in range(1,5): cols+=[np.cos(2*np.pi*k*x),np.sin(2*np.pi*k*x)]
    A=np.vstack(cols).T; c,*_=np.linalg.lstsq(A,prof,rcond=None)
    r=(prof-A@c)*1e3
    print('  100-bin residual after 4 harmonics (ppt), rms %.2f:'%np.std(r))
    print('   '+' '.join(f'{v:4.1f}' for v in r[:50])); print('   '+' '.join(f'{v:4.1f}' for v in r[50:]))
