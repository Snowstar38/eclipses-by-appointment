"""R1602's eclipse times in every SPOC, TESS-SPOC and QLP light curve on MAST's bucket (timing/ruwe_all_sectors.py keys/load;
QLP sectors 14-15 and 100 on left out for their clock): each event fitted for its centre with the sector's trapezoid
from precession_budget.py; a line and a parabola in cycle number; per-sector mean residuals; light travel on Gaia DR4's
outer orbit (P3 1985 d, e 0.533 fixed; periastron time and omega on a grid, amplitude and ephemeris linear) and the
tertiary mass it implies at DR4's i3 = 40.9 deg. Run from this folder: python3 r1602_times.py R1602 > r1602-times-output.txt"""
import sys, os, csv, math, numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); sys.path.insert(0,os.path.join(H,'../ffi-pixels')); sys.path.insert(0,os.path.join(H,'../novelty')); sys.path.insert(0,os.path.join(H,'../timing'))

import precession_budget as PB, precession_cube as PC, ruwe_all_sectors as RA, tess_cube as TC, ffi_wcs as W
from scipy.optimize import least_squares
J={j[0]:j for j in PC.targets()}
k=sys.argv[1]
_,tic,(ra,dec),P,T0,T14,f,_,q=J[k]
def lcs():
    for key in RA.keys(tic):
        pr=RA.product(key); s=RA.sector(key)
        if pr=='qlp' and (s in (14,15) or s>=100): continue
        r=RA.load(key, raw=(pr=='qlp'))
        if r is not None: yield pr,s,r[0],r[1]
out=[]
for pr,s,t,fl in lcs():
    c=120/86400 if pr=='spoc' else PC.cad(s)
    ev=PB.events(dict(TIME=t,SAP_FLUX=fl,QUALITY=np.zeros(len(t))),P,T0,T14,s)
    if ev is None: continue
    fr=PB.fitsec(ev,T14,0.025,f,c)
    if fr is None: continue
    tcs,dep,TT=fr[0]
    n0=math.ceil((t.min()-T0)/P-0.1); n1=math.floor((t.max()-T0)/P+0.1)
    for n in range(n0,n1+1):
        tc=T0+n*P; w=np.abs(t-tc)<1.6*T14; o=w&(np.abs(t-tc)>0.65*T14)
        if w.sum()<8 or o.sum()<4 or (np.abs(t-tc)<0.4*T14).sum()<3: continue
        cc=np.polyfit(t[o]-tc,fl[o],1); y=fl[w]/np.polyval(cc,t[w]-tc); x=t[w]-tc
        e=np.std(fl[o]/np.polyval(cc,t[o]-tc))+1e-6
        r=least_squares(lambda p:(y-PB.trap(x,p[0],dep,TT,f,c))/e,[tcs],bounds=([-0.05],[0.05]))
        Jm=r.jac; ch=(r.fun**2).sum()/max(len(y)-1,1)
        err=math.sqrt(1/(Jm.T@Jm)[0,0]*max(1,ch))
        out.append((pr,s,n,tc+r.x[0],err))
out.sort(key=lambda z:z[3])
t=np.array([z[3] for z in out]); n=np.array([z[2] for z in out]); e=np.array([z[4] for z in out])
w=1/e**2; A=np.vstack([np.ones_like(n),n]).T
for deg in (1,2):
    A=np.vstack([n**i for i in range(deg+1)]).T.astype(float)
    C=np.linalg.inv(A.T@(A*w[:,None])); b=C@(A.T@(w*t)); res=t-A@b
    print(deg,'chi2',round(float((res**2*w).sum()),1),'n',len(t), 'P',b[1] if deg>=1 else '', 'quad', b[2] if deg==2 else '', '+-', math.sqrt(C[2,2]) if deg==2 else '')
A=np.vstack([np.ones_like(n),n]).T.astype(float); C=np.linalg.inv(A.T@(A*w[:,None])); b=C@(A.T@(w*t)); res=(t-A@b)*1440
import collections
g=collections.defaultdict(list)
for z,r in zip(out,res): g[(z[0],z[1])].append((r,z[4]*1440))
for kk in sorted(g,key=lambda x:x[1]):
    v=np.array(g[kk]); ww=1/v[:,1]**2; m=(v[:,0]*ww).sum()/ww.sum(); em=1/math.sqrt(ww.sum())
    print(kk, len(v), f'{m:+.2f} +- {em:.2f} min', 'scatter', round(float(np.std(v[:,0])),2), 'med err', round(float(np.median(v[:,1])),2))

# light travel on DR4's orbit: P3, e3 fixed; periastron time and omega on a grid; amplitude and ephemeris linear
P3, e3 = 1985.0, 0.533
def kep(M, e):
    E = M.copy()
    for _ in range(50): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    return E
best = None
for tp in np.linspace(0, P3, 120, endpoint=False):
    M = 2*np.pi*(t - tp)/P3; E = kep(np.mod(M, 2*np.pi), e3)
    nu = 2*np.arctan2(np.sqrt(1+e3)*np.sin(E/2), np.sqrt(1-e3)*np.cos(E/2))
    for om in np.radians(np.arange(0, 360, 5)):
        g = (1 - e3**2)/(1 + e3*np.cos(nu))*np.sin(nu + om)
        A = np.vstack([np.ones_like(n), n, g]).T.astype(float)
        C = np.linalg.inv(A.T@(A*w[:, None])); b = C@(A.T@(w*t)); c2 = float(((t - A@b)**2*w).sum())
        if best is None or c2 < best[0]: best = (c2, tp, np.degrees(om), b[2]*1440, math.sqrt(C[2, 2])*1440)
print('LTT on DR4 P3/e3: chi2', round(best[0], 1), 'tp', round(best[1]), 'omega', best[2], 'amp_min', round(best[3], 2), '+-', round(best[4], 2))
a12sini = abs(best[3])*60*299792.458/1.496e8   # au
for i3 in (40.9,):
    a12 = a12sini/math.sin(math.radians(i3)); f = a12**3/(P3/365.25)**2
    print('a12 sin i (au)', round(a12sini, 3), 'a12', round(a12, 3), 'mass function-like m3^3/Mt^2 =', round(f, 3))
    for M12 in (1.5, 2.0, 2.5):
        m3 = 0.1
        for _ in range(100): m3 = (f*(M12 + m3)**2)**(1/3)
        print('  M12', M12, 'm3', round(m3, 2))
