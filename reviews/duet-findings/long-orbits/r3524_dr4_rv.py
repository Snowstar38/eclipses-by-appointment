"""Gaia DR4's epoch velocities of R3524's two stars (r3524-dr4-epoch-rv.csv, the RvsEpochParametersDouble product, 28 epochs) against the
orbit its eclipses gave before the velocities were read (r3524_double.py): P 45.97378 d, circular, conjunction BTJD 1527.58621,
43 km/s for each star. Gaia's labels swap between twins, so each epoch takes the assignment nearer the model, for every model alike.
BTJD = obs_time_rv - 1802.5. The two epochs where the prediction puts the lines within 20 km/s of each other (blended; one is
inside an eclipse) are left out, and Gaia gives one of them -331 km/s.
Prints the prediction with only gamma free, the fitted orbit, the eccentric orbits at half the period, a period scan, masses and radii.
Run from the repository root:  python3 reviews/duet-findings/long-orbits/r3524_dr4_rv.py > reviews/duet-findings/long-orbits/r3524-dr4-rv-output.txt"""
import os,math,numpy as np,pandas as pd
from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__));d=pd.read_csv(os.path.join(H,'r3524-dr4-epoch-rv.csv'))
P0,T0=45.97378,1527.58621;t=d.obs_time_rv.values-1802.5;ph=(t-T0)/P0;ph-=np.round(ph*2)/2
use=86*np.abs(np.sin(2*np.pi*ph))>20;t=t[use];d=d[use]
V=d[['radial_velocity_primary','radial_velocity_secondary']].values
E=d[['radial_velocity_primary_error','radial_velocity_secondary_error']].values;CV=d.covariance_v1_v2.values
def orb(t,P,Tc,e,w):                                  # unit curve of star 1, which is in front at Tc
    nu0=-math.pi/2-w                                 # true anomaly at star 1's inferior conjunction
    E0=2*math.atan2(math.sqrt(1-e)*math.sin(nu0/2),math.sqrt(1+e)*math.cos(nu0/2));M=E0-e*math.sin(E0)+2*np.pi*(t-Tc)/P
    x=M+e*np.sin(M)
    for _ in range(60): x=x-(x-e*np.sin(x)-M)/(1-e*np.cos(x))
    nu=2*np.arctan2(math.sqrt(1+e)*np.sin(x/2),math.sqrt(1-e)*np.cos(x/2));return np.cos(nu+w)+e*math.cos(w)
def res(m1,m2,jit):
    c11=E[:,0]**2+jit**2;c22=E[:,1]**2+jit**2;l11=np.sqrt(c11);l21=CV/l11;l22=np.sqrt(c22-l21**2)   # whitened by each epoch's 2x2 covariance
    def wh(a,b): x=(V[:,0]-a)/l11;return np.stack([x,(V[:,1]-b-l21*x)/l22],1)
    r0,r1=wh(m1,m2),wh(m2,m1);sw=(r1**2).sum(1)<(r0**2).sum(1);return np.where(sw[:,None],r1,r0),sw
def model(p,P=None,ecc=False):
    g,K1,K2=p[:3];P_=p[3] if P is None else P;Tc=p[4];e,w=(math.hypot(p[5],p[6]),math.atan2(p[6],p[5])) if ecc else (0.,0.)
    f=orb(t,P_,Tc,min(e,.95),w);return g+K1*f,g-K2*f
rms=lambda m:np.sqrt(np.mean([min(((v-np.array([a,b]))**2).mean(),((v-np.array([b,a]))**2).mean()) for v,a,b in zip(V,*m)]))
print(f'{len(t)} epochs with separated lines, BTJD {t.min():.0f}-{t.max():.0f}, median errors {np.median(E[:,0]):.2f}, {np.median(E[:,1]):.2f} km/s')
q=least_squares(lambda g:res(*model([g[0],43,43,P0,T0]),2.)[0].ravel(),[31.]);m=model([q.x[0],43,43,P0,T0])
flat=least_squares(lambda g:res(np.full(len(t),g[0]),np.full(len(t),g[1]),2.)[0].ravel(),[72.,-10.])
print(f'PREDICTION, only gamma free ({q.x[0]:.2f}): rms {rms(m):.2f} km/s over {2*len(t)} velocities; two constant velocities instead: rms {rms((np.full(len(t),flat.x[0]),np.full(len(t),flat.x[1]))):.2f}')
f=lambda p:res(*model(p),JIT)[0].ravel()
JIT=0.
for _ in range(30):                                   # jitter that brings chi2 to the degrees of freedom
    z=least_squares(f,[31,43,43,P0,T0],x_scale=[1,1,1,.01,.1]);dof=2*len(t)-5;c=2*z.cost;JIT=math.sqrt(max(0,JIT**2+1.2*(c/dof-1)*(1+JIT**2)*.7))
cov=np.linalg.inv(z.jac.T@z.jac);s=np.sqrt(np.diag(cov));g,K1,K2,P,Tc=z.x;sw=res(*model(z.x),JIT)[1]
print(f'circular, all free: gamma {g:.2f}+-{s[0]:.2f} K1 {K1:.2f}+-{s[1]:.2f} K2 {K2:.2f}+-{s[2]:.2f} P {P:.4f}+-{s[3]:.4f} Tc {Tc:.3f}+-{s[4]:.3f} jitter {JIT:.2f} rms {rms(model(z.x)):.2f}; eclipse P is {(P0-P)/s[3]:+.1f} sigma away, Tc {(T0-Tc)*24:+.1f} h; {sw.sum()} of {len(t)} labels swapped')
k2=1.0361e-7;mt=k2*(K1+K2)**2*P0;m1,m2=mt*K2,mt*K1
z4=least_squares(lambda p:f([*p,P0,T0]),[g,K1,K2]);g,K1,K2=z4.x;s3=np.sqrt(np.diag(np.linalg.inv(z4.jac.T@z4.jac)))
m1,m2=k2*(K1+K2)**2*P0*K2,k2*(K1+K2)**2*P0*K1;dk=np.random.default_rng(1).multivariate_normal(z4.x,np.linalg.inv(z4.jac.T@z4.jac),20000)
a=0.0197657*(K1+K2)*P0
print(f'at the eclipse ephemeris: gamma {g:.2f}+-{s3[0]:.2f} K1 {K1:.2f}+-{s3[1]:.2f} K2 {K2:.2f}+-{s3[2]:.2f} chi2 {2*z4.cost:.1f}/{2*len(t)-3}; mass ratio m2/m1 {K1/K2:.3f}+-{np.std(dk[:,1]/dk[:,2]):.3f}')
print(f'  m1 sin3i {m1:.3f}+-{np.std(k2*(dk[:,1]+dk[:,2])**2*P0*dk[:,2]):.3f}  m2 sin3i {m2:.3f}+-{np.std(k2*(dk[:,1]+dk[:,2])**2*P0*dk[:,1]):.3f} Msun  a sin i {a:.1f} Rsun  (star 1 is in front at the deeper, even eclipse)')
ze=min((least_squares(lambda p:f([*p[:3],P0,T0,p[3],p[4]]) if False else res(*model([*p[:3],P0,T0,p[3],p[4]],ecc=True),JIT)[0].ravel(),[g,K1,K2,x,y]) for x,y in((.02,.01),(-.02,.02),(0,-.03))),key=lambda q:q.cost)
se=np.sqrt(np.diag(np.linalg.inv(ze.jac.T@ze.jac)));print(f'  eccentric: e cos w {ze.x[3]:+.4f}+-{se[3]:.4f} e sin w {ze.x[4]:+.4f}+-{se[4]:.4f}, chi2 {2*ze.cost:.1f}')
rng=np.random.default_rng(3);best=[]
for k in range(300):
    e,w=rng.uniform(0,.9),rng.uniform(-np.pi,np.pi)
    try: h=least_squares(lambda p:res(*model([*p[:3],P0/2,p[3],p[4],p[5]],ecc=True),JIT)[0].ravel(),[g,43,43,T0+rng.uniform(0,P0/2),e*np.cos(w),e*np.sin(w)],bounds=([-50,0,0,1400,-.94,-.94],[90,500,500,1700,.94,.94]),max_nfev=60)
    except Exception: continue
    best.append((2*h.cost,h.x))
best.sort(key=lambda r:r[0]);c,p=best[0]
z5=best;print(f'half the period, eccentric, any phase, 300 starts: chi2 {c:.0f} against {2*z4.cost:.0f}, rms {rms(model([*p[:3],P0/2,p[3],p[4],p[5]],ecc=True)):.1f} km/s, e {math.hypot(p[4],p[5]):.2f}, K {p[1]:.0f}, {p[2]:.0f}')
print('circular orbits, the best of every trial period 5-400 d (gamma, K1, K2, phase free), as chi2:')
D=np.abs(V[:,0]-V[:,1]);W=1/(E[:,0]**2+E[:,1]**2-2*CV+2*JIT**2);out=[]
for fr in np.arange(1/400,1/5,2.5e-5):
    ps=np.linspace(0,.5,40,endpoint=False);X=np.abs(np.sin(2*np.pi*(fr*(t[None,:]-T0)+ps[:,None])));A=(X*D*W).sum(1)/(X*X*W).sum(1);out.append((((D-A[:,None]*X)**2*W).sum(1).min(),1/fr))
out.sort();sel=[]
for c,P_ in out:
    if all(abs(P_/q-1)>.01 for _,q in sel): sel.append((c,P_))
    if len(sel)==5: break
print('  line separation alone: '+', '.join(f'{P_:.2f} d {c:.0f}' for c,P_ in sel)+f'  (24 dof)')
rs=math.sin(math.pi*51.63/24/P0)
print(f'grazing geometry: with d0/R 1.18 of r3524_double.py and T14 51.63 h, R/a = {rs/math.sqrt(4-1.18**2):.4f}')
r=rs/math.sqrt(4-1.18**2);ci=1.18*r;si=math.sqrt(1-ci*ci);print(f'  i {math.degrees(math.acos(ci)):.1f} deg, masses {m1/si**3:.2f} and {m2/si**3:.2f} Msun, a {a/si:.1f} Rsun, mean radius {r*a/si:.2f} Rsun, log g {math.log10(27400*(m1+m2)/2/si**3/(r*a/si)**2):.2f}')
print('phase  sep(obs) sep(model)  mean(obs)');fm=orb(t,P0,T0,0,0)
for i in np.argsort(((t-T0)/P0)%1): print(f'{((t[i]-T0)/P0)%1:.3f} {D[i]:6.1f} {abs((K1+K2)*fm[i]):6.1f} {V[i].mean():6.1f}')
al=pd.read_csv(os.path.join(H,'r3524-dr4-epoch-rv.csv'));ta=al.obs_time_rv.values-1802.5;pa=((ta-T0)/P0)%1
print('left out:');[print(f'  phase {q:.3f}: predicted line separation {abs(86*math.sin(2*math.pi*q)):.0f} km/s; Gaia gives {x:.1f} and {y:.1f}') for q,x,y,u in zip(pa,al.radial_velocity_primary,al.radial_velocity_secondary,use) if not u]
