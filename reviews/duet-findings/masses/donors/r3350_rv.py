"""R3350's Gaia DR4 epoch velocities (house pull, 37 epochs; r3350-dr4-epoch-rv.csv) on the eclipse clock: does the hot star swing at the phase and size its lobe-filling companion asks, and is Gaia's e 0.35 real?
Circular and eccentric orbits at the eclipse period, which the velocities and the TESS sectors (clocks.csv) fix together; errors as published plus a jitter fitted by likelihood.
Run from the repository root:  python3 reviews/duet-findings/masses/donors/r3350_rv.py > reviews/duet-findings/masses/donors/r3350-rv-output.txt   (2 min)"""
import os,numpy as np,pandas as pd
from scipy.optimize import minimize
H=os.path.dirname(os.path.abspath(__file__));d=pd.read_csv(os.path.join(H,'r3350-dr4-epoch-rv.csv'));d=d[d.rv_validity_flag];t,v,e=d.btjd.values,d.radial_velocity.values,d.radial_velocity_error.values
x=pd.read_csv(os.path.join(H,'..','beaming','sweep-all.csv')).set_index('row_id').loc['R3350'];q=pd.read_csv(os.path.join(H,'clocks.csv'));q=q[(q.row_id=='R3350')&(q.err_min<4)]
n=np.round((q.btjd-x['T0'])/x.P).values;y=x['T0']+n*x.P+q.shift_min.values/1440;P=(y[-1]-y[0])/(n[-1]-n[0]);T0=y[-1];eP=np.hypot(.0015,.0015)/(n[-1]-n[0]);print(f'eclipse clock: P {P:.6f} +- {eP:.6f} d, T0 {T0:.4f}; carried to the velocities it is good to {abs(t.mean()-T0)/P*eP*24:.1f} h')
def model(p,ecc):
    g,K,dt,P_=p[:4];M=2*np.pi*(t-T0-dt)/P_
    if not ecc: return g-K*np.sin(M)
    h,k=p[4:6];ec=np.hypot(h,k);w=np.arctan2(h,k)
    if ec>.9: return np.full(len(t),1e3)
    nu0=np.pi/2-w;E0=2*np.arctan(np.sqrt((1-ec)/(1+ec))*np.tan(nu0/2));A=M+E0-ec*np.sin(E0);E=A+ec*np.sin(A)
    for _ in range(40): E=E-(E-ec*np.sin(E)-A)/(1-ec*np.cos(E))
    nu=2*np.arctan2(np.sqrt(1+ec)*np.sin(E/2),np.sqrt(1-ec)*np.cos(E/2));return g+K*(np.cos(nu+w)+ec*np.cos(w))
def L(p,ecc): s2=e**2+p[-1]**2;return .5*(((v-model(p,ecc))**2/s2)+np.log(s2)).sum()+.5*((p[3]-P)/eP)**2
R={}
for ecc in(0,1):
    b=None
    for dt in np.arange(-.3,.31,.1):
        for hk in([(0,0)] if not ecc else [(.2,0),(-.2,0),(0,.2),(0,-.2),(.35,0)]):
            r=minimize(L,[np.median(v),20,dt,P]+(list(hk) if ecc else [])+[4],args=(ecc,),method='Nelder-Mead',options=dict(maxiter=8000,maxfev=8000,xatol=1e-6,fatol=1e-6))
            if b is None or r.fun<b.fun: b=r
    p=b.x;B=[];rng=np.random.default_rng(2);tt,vv,ee=t.copy(),v.copy(),e.copy()
    for _ in range(100):
        i=rng.integers(0,len(tt),len(tt));t,v,e=tt[i],vv[i],ee[i];B.append(minimize(L,p,args=(ecc,),method='Nelder-Mead',options=dict(maxiter=1500)).x)
    t,v,e=tt,vv,ee;s=np.std(B,0);c=(((v-model(p,ecc))/e)**2).sum();R[ecc]=b.fun
    print(('eccentric' if ecc else 'circular')+f': K1 {abs(p[1]):.1f} +- {s[1]:.1f} km/s, conjunction {p[2]*24:+.1f} +- {s[2]*24:.1f} h from the eclipse clock, jitter {abs(p[-1]):.1f} km/s, chi2 on published errors {c:.0f} for {len(t)}'+(f', e {np.hypot(*p[4:6]):.2f}, e sin w {p[4]:+.2f} +- {s[4]:.2f}, e cos w {p[5]:+.2f} +- {s[5]:.2f}' if ecc else ''))
print(f'2 dlnL for the eccentricity (2 parameters): {2*(R[0]-R[1]):.1f}')
