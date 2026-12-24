"""R3524 (TIC 155813542): its period is twice the tabled 22.98681 d. Four tests.
1. Ellipsoidal light: near-equal discs in uniform overlap reproduce depth and T14 at P and at 2P; the giants' tidal
   distortion this needs at P is compared with the out-of-eclipse light (QLP SAP, sectors 7, 8, 34, 61, 88; 6-h bins; each
   stretch over 4.5 d with its own line; -cos 2 phi amplitude).
2. Velocities: K of each twin at P and 2P against Gaia DR4's K1 (44.3 km/s).
3. Sizes: the twins' radii against Gaia DR3's parallax, G and BP-RP.
4. Parity: seven eclipses on the full-frame cubes to 2026 December (sectors 8-111; one overlap-of-twins shape, free centre,
   depth, quadratic baseline and a step at each gap), even against odd cycles.
Run from the repository root:  python3 reviews/duet-findings/long-orbits/r3524_double.py > reviews/duet-findings/long-orbits/r3524-double-output.txt
Needs numpy, scipy, pandas, astropy."""
import os, sys, multiprocessing as mp
import numpy as np, pandas as pd
from scipy.optimize import brentq, least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import qlp
TIC, P, T0, T14 = 155813542, 22.98681, 1527.585, 49.5
def ov(d, r=1.):
    return 0. if d >= 2*r else 2*r*r*np.arccos(d/2/r) - d/2*np.sqrt(4*r*r - d*d)
for PP in (P, 2*P):
    d0 = brentq(lambda d: ov(d)/(2*np.pi) - 0.062, .01, 1.999); s, c = np.sin(np.pi*T14/24/PP), np.cos(np.pi*T14/24/PP)
    r = s/np.sqrt(4 - c*c*d0*d0); ci = d0*r; A = .15*(15 + .6)*(1 + .4)/(3 - .6)*r**3*(1 - ci**2)*1e3
    print(f'P {PP:.4f} d: twins of R/a {r:.3f}, i {np.degrees(np.arccos(ci)):.1f} deg, ellipsoidal semi-amplitude {A:.1f} ppt;', '; '.join(
        f'M {M:.1f} Msun: R {r*215.03*(M*(PP/365.25)**2)**(1/3):.1f} Rsun, K {213*(M/PP)**(1/3)/2*np.sqrt(1 - ci**2):.0f} km/s each' for M in (2.5, 3.2, 5.)))
num = []
for s, (t, f) in sorted(qlp.allsec(TIC, (7, 8, 34, 61, 88)).items()):
    f = f/np.median(f); br = np.r_[0, np.where(np.diff(t) > .3)[0] + 1, len(t)]
    for i, j in zip(br[:-1], br[1:]):
        x, y = t[i:j], f[i:j]; ph = ((x - T0)/P + .5) % 1 - .5; m = (np.abs(ph*P) > 1.15) & (x > x[0] + .8) & (x < x[-1] - .3); x, y = x[m], y[m]
        if len(x) < 100 or np.ptp(x) < 4.5: continue
        b = np.round((x - x[0])/.25).astype(int); u = np.unique(b); X = np.array([x[b == k].mean() for k in u]); Y = np.array([np.median(y[b == k]) for k in u])
        p = np.linalg.lstsq(np.stack([np.ones(len(X)), X - X.mean(), -np.cos(4*np.pi*(X - T0)/P)], 1), Y, rcond=None)[0]; num.append(p[2]*1e3)
        print(f'  s{s} {X[0]:.1f}-{X[-1]:.1f}: ellipsoidal semi-amplitude at P {p[2]*1e3:+.1f} ppt')
num = np.array(num); print(f'  {len(num)} stretches: mean {num.mean():+.1f} +- {num.std(ddof=1)/len(num)**.5:.1f} ppt (stretch scatter {num.std(ddof=1):.1f})')
g = pd.read_csv(os.path.join(HERE, 'gaia-dr3-rows.csv')).set_index('source_id').loc[5692671429341938688]
for AG in (0, .5, 1.):
    MG = g.phot_g_mean_mag + 5*np.log10(g.parallax/100) - AG + .753; c = g.phot_bp_mean_mag - g.phot_rp_mean_mag - AG/2; T = 5040/(.4929 + .5092*c - .0353*c*c); x = T - 5772
    bc = .06 + 6.731e-5*x - 6.647e-8*x**2 + 2.859e-11*x**3 - 7.197e-15*x**4; print(f'Gaia, A_G {AG}: each twin M_G {MG:.2f}, {T:.0f} K, {np.sqrt(10**(-.4*(MG + bc - 4.74)))*(5772/T)**2:.1f} Rsun')

# 4. seven eclipses on the full-frame cubes, cut by orbit gaps in s61, s88, s109 and s111, so each gap may carry a flux step
def cube(s):
    sys.path.insert(0, os.path.join(HERE, '..', 'timing')); a, sys.argv = sys.argv, [sys.argv[0]]
    import cube_retime as CR
    sys.argv = a; r = CR.cube_lc(s, 123.9638, -28.91959); return s, (r[0], r[1])
with mp.Pool(7) as pool: L = dict(pool.map(cube, (8, 34, 61, 88, 109, 110, 111)))
ev=[]
for s,k in((8,0),(34,31),(61,63),(88,95),(109,122),(110,123),(111,124)):
    t,f=L[s];b=np.floor(t*48).astype(int);u=np.unique(b);n=np.array([(b==q).sum() for q in u]);u=u[n>=.5*np.median(n)]
    x=np.array([t[b==q].mean() for q in u]);y=np.array([np.median(f[b==q]) for q in u]);c=1527.5833+22.98681*k;m=np.abs(x-c)<1.75;ev.append((s,k,c,x[m],y[m]/np.median(y[m])))
# shape: smooth symmetric profile: grazing twin discs with uniform overlap, T, d0 ; shared; sin approx
def ov(d): d=np.clip(d,0,2);return 2*np.arccos(d/2)-d/2*np.sqrt(4-d*d)
def shape(x,T,d0): return ov(np.sqrt(d0*d0+(4-d0*d0)*(x/(T/2))**2))/ov(d0)
def fit1(t,f,_,T,d0,tc,deg):
    u=(t-tc)/2;cols=[-shape(t-tc,T,d0),np.ones(len(t)),u,u*u]
    g=np.where(np.diff(t)>.08)[0]
    for i in g:
        if min(i+1,len(t)-i-1)>6: cols.append((np.arange(len(t))>i)*1.)
    A=np.stack(cols,1);p,*_=np.linalg.lstsq(A,f,rcond=None);return p,f-A@p
def res(p):
    o=[]
    for i,(s,k,c,x,y) in enumerate(ev):
        _,r=fit1(x,y,1,p[0],p[1],c+p[2+i],2);o.append(r/5e-4)
    return np.concatenate(o)
q=least_squares(res,np.r_[2.06,1.5,np.zeros(len(ev))],loss='soft_l1',x_scale=np.r_[.05,.1,np.full(len(ev),.02)],bounds=(np.r_[1.7,.3,np.full(len(ev),-.4)],np.r_[2.4,1.9,np.full(len(ev),.4)]))
print('T14 %.2f h d0/R %.2f'%(q.x[0]*24,q.x[1]))
T=[]
for i,(s,k,c,x,y) in enumerate(ev):
    p,r=fit1(x,y,1,q.x[0],q.x[1],c+q.x[2+i],2);z=least_squares(lambda v:fit1(x,y,1,q.x[0],q.x[1],c+v[0],2)[1],[q.x[2+i]],x_scale=.02);kk=len(r)//6;be=max(1,r[:kk*6].reshape(kk,6).mean(1).std()*6**.5/r.std());e=r.std()*be/np.sqrt((z.jac.T@z.jac)[0,0])*1440
    T.append((k,c+z.x[0],e,p[0]*1e3));print(s,k,'odd' if k%2 else 'even',round(c+z.x[0],4),'+-%.1f min'%e,'depth %.1f'%(p[0]*1e3),'O-C %.0f min'%(z.x[0]*1440),'rms %.2f'%(r.std()*1e3))
T=np.array(T);k=T[:,0];w=1/np.hypot(T[:,2],8)
A1=np.stack([np.ones(len(k)),k],1);A2=np.stack([np.ones(len(k)),k,(k%2==0)*1.],1)
g=k!=63
for nm in(0,1):
    e_=T[:,3][g&(k%2==nm)];print('even' if nm==0 else 'odd','depths without s61: mean %.1f +- %.1f ppt'%(e_.mean(),e_.std(ddof=1)/len(e_)**.5))
for A,l in((A1,'one line'),(A2,'line + parity offset')):
    p,*_=np.linalg.lstsq(A[g]*w[g][:,None],T[g,1]*w[g],rcond=None);r=(T[:,1]-A@p)*1440;C=np.linalg.inv((A[g]*w[g][:,None]).T@(A[g]*w[g][:,None]));print(l,'(s61 left out):',np.round(p,5), 'chi2 %.1f'%((r[g]*w[g])**2).sum(),np.round(r,0),'err',np.sqrt(np.diag(C)))

for kk in range(125,130): print('next: cycle %d BTJD %.2f'%(kk,p[0]+p[1]*kk))
