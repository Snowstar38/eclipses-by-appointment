"""R756 as a calibrator for the AstroSpectroSB1 reasoning: its Gaia DR3 orbit (26.537 d) is the eclipse orbit itself,
so every quantity the triples entries infer from such an orbit can be checked against the eclipses.
Gaia: Monte Carlo over the Thiele-Innes errors (correlations ignored) for i, omega_1 = atan2(C, H), a1 sin i (C, H in
au) and the photocentre a0 (A, B, F, G in mas). Eclipses: the three primaries with fine sampling (s3 SPOC 2-min, s30
and s31 TESS-SPOC 10-min; QLP SAP in s97 checked for coverage only), each divided by a quadratic baseline, fitted with
batman on one period (26.532911 d) with Gaia's e and omega fixed: t0, a/R1, k = R2/R1, b; quadratic limb darkening
0.40, 0.22; exposure supersampled. The fit gives |90 - i| for comparison with Gaia's astrometric i and the density
rho1 (1 + q); the secondary conjunction's phase and impact parameter follow from e and omega, and the light at each
covered secondary conjunction is read off (median within 0.15 d against 0.3-1.0 d). Masses: Gaia's mass function
with the eclipse's i, for a G8 dwarf primary of 0.85-1.00 Msun (M_G 5.07, BP-RP 0.89).
Needs numpy, scipy, astropy, batman-package. Run from the repository root (network: stpubdata):
  python3 reviews/duet-findings/triples/r756_calibrator.py > reviews/duet-findings/triples/r756-calibrator-output.txt"""
import sys, os, csv, numpy as np, batman
from scipy.optimize import least_squares
sys.path.insert(0,'reviews/duet-findings/timing'); sys.path.insert(0,'reviews/duet-findings/triples')
import ruwe_all_sectors as R
R.CACHE=os.path.expanduser('~/.cache/eba-tess/r756')
x={r['review_id']:r for r in csv.DictReader(open('reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_two_body_orbit.csv'))}['R756']
g=lambda k: float(x[k]); s=lambda k: float(x[k+'_error'])
rng=np.random.default_rng(5)
def ti(A,B,F,G):
    u=(A*A+B*B+F*F+G*G)/2; v=A*G-B*F; a=np.sqrt(u+np.sqrt((u+v)*(u-v))); return a, np.degrees(np.arccos(np.clip(v/a**2,-1,1)))
N=20000
S={k:rng.normal(g(k),s(k),N) for k in ('a_thiele_innes','b_thiele_innes','f_thiele_innes','g_thiele_innes','c_thiele_innes','h_thiele_innes','eccentricity')}
a0,inc=ti(S['a_thiele_innes'],S['b_thiele_innes'],S['f_thiele_innes'],S['g_thiele_innes'])
a1si=np.hypot(S['c_thiele_innes'],S['h_thiele_innes']); w1=np.degrees(np.arctan2(S['c_thiele_innes'],S['h_thiele_innes']))
plx=g('parallax'); pc=lambda v,d=3: f"{np.median(v):.{d}f} ({np.percentile(v,16):.{d}f}-{np.percentile(v,84):.{d}f})"
print("Gaia: i",pc(inc,1),"|90-i|",pc(np.abs(90-inc),1),"omega1",pc(w1%360,1),"a1 sin i au",pc(a1si,4),"a0 au",pc(a0/plx,4),"a0/a1",pc(a0/plx/(a1si/np.sin(np.radians(inc)))))
# eclipses
best={}
for k in R.keys(200743349):
    sct,p=R.sector(k),R.product(k)
    if p=='qlp' and sct>=100: continue
    if sct not in best or ['spoc','tess-spoc','qlp'].index(p)<['spoc','tess-spoc','qlp'].index(best[sct][0]): best[sct]=(p,k)
P=26.532911; e0=g('eccentricity'); w0=float(np.degrees(np.arctan2(g('c_thiele_innes'),g('h_thiele_innes'))))
T=[];F=[];E=[];C=[]
tc_obs=[1392.73,2135.656,2162.187]
for sct,(p,k) in sorted(best.items()):
    t,f=R.load(k,raw=(p=='qlp'))
    for tc in tc_obs:
        m=np.abs(t-tc)<0.6
        if m.sum()<20: continue
        oot=m&(np.abs(t-tc)>0.15)
        c=np.polyfit(t[oot]-tc,f[oot],2); y=f[m]/np.polyval(c,t[m]-tc)
        sd=np.std(y[np.abs(t[m]-tc)>0.15])
        T.append(t[m]);F.append(y);E.append(np.full(m.sum(),sd));C.append(np.full(m.sum(),np.median(np.diff(t))))
        print(sct,p,tc,m.sum(),f"oot rms {sd*1e3:.2f} ppt")
cad=np.concatenate(C); T=np.concatenate(T);F=np.concatenate(F);E=np.concatenate(E)
def model(q,tt=T,cc=cad,w=w0,e=e0):
    t0,ar,k,b=q
    inc=np.degrees(np.arccos(b/ar*(1+e*np.sin(np.radians(w)))/(1-e*e)))
    pm=batman.TransitParams(); pm.t0=t0;pm.per=P;pm.rp=k;pm.a=ar;pm.inc=inc;pm.ecc=e;pm.w=w;pm.u=[0.40,0.22];pm.limb_dark='quadratic'
    out=np.empty_like(tt)
    for cv in np.unique(cc):
        mm=cc==cv; ex=max(1,int(round(cv*1440/2)))
        mo=batman.TransitModel(pm,tt[mm],supersample_factor=ex,exp_time=cv); out[mm]=mo.light_curve(pm)
    return out, inc
# t0: anchor at the s3 event; all events on one period
def res(q): return (F-model(q)[0])/E
best_=None
for b0 in (0.3,0.6,0.8,0.9,1.0):
    L=least_squares(res,[1392.73,30.,0.36,b0],bounds=([1392.6,5,0.1,0],[1392.9,200,0.8,1.5]))
    if best_ is None or L.cost<best_.cost: best_=L
q=best_.x; J=best_.jac; cov=np.linalg.inv(J.T@J)*(2*best_.cost/(len(F)-4))
mo,incf=model(q)
print("eclipse fit (Gaia e, omega fixed): t0 %.4f a/R1 %.1f ± %.1f k %.3f ± %.3f b %.3f ± %.3f -> |90-i| %.2f deg, chi2/dof %.2f, depth %.0f ppt"%(q[0],q[1],np.sqrt(cov[1,1]),q[2],np.sqrt(cov[2,2]),q[3],np.sqrt(cov[3,3]),abs(90-incf),2*best_.cost/(len(F)-4),(1-mo.min())*1e3))
# residual timing check: same period across events?
for tc in tc_obs:
    m=np.abs(T-tc)<0.6
    print("  event",tc,"resid rms ppt %.2f"%(np.std((F-mo)[m])*1e3))
# stellar density from a/R1 (M2 << M1 correction ignored: rho1 (1+q) = 3 pi (a/R)^3 / (G P^2))
Gc=6.674e-11; Ps=P*86400
rho=3*np.pi*q[1]**3/(Gc*Ps**2)/1000
print("rho1 (1+q) = %.2f g/cc (Sun 1.41)"%rho)
# secondary conjunction geometry
w=np.radians(w0); e=e0
nu_p=np.pi/2-w; nu_s=3*np.pi/2-w
rp=(1-e*e)/(1+e*np.cos(nu_p)); rs=(1-e*e)/(1+e*np.cos(nu_s))
def M_of(nu):
    E_=2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(nu/2)); return E_-e*np.sin(E_)
dph=((M_of(nu_s)-M_of(nu_p))/(2*np.pi))%1
bs=q[3]*rs/rp
print(f"secondary conjunction at phase {dph:.4f} after primary; separation ratio r_s/r_p {rs/rp:.2f}; impact parameter there {bs:.2f} (eclipse needs < 1 + k = {1+q[2]:.2f})")
# coverage of the secondary in TESS
for sct,(p,k) in sorted(best.items()):
    t,f=R.load(k,raw=(p=='qlp'))
    n0=np.ceil((t.min()-q[0])/P-dph); n1=np.floor((t.max()-q[0])/P-dph)
    for n in np.arange(n0,n1+1):
        ts=q[0]+(n+dph)*P; m=np.abs(t-ts)<0.15; o=(np.abs(t-ts)>0.3)&(np.abs(t-ts)<1.0)
        if m.sum()>5 and o.sum()>10:
            print(f"  s{sct} {p}: secondary conjunction {ts:.3f}: in - out {(np.median(f[m])/np.median(f[o])-1)*1e3:+.2f} ppt ({m.sum()} pts)")
    # primaries covered?
    n0=np.ceil((t.min()-q[0])/P); n1=np.floor((t.max()-q[0])/P)
    for n in np.arange(n0,n1+1):
        tp=q[0]+n*P; m=np.abs(t-tp)<0.05
        print(f"  s{sct} {p}: primary at {tp:.3f}: {m.sum()} pts in core, min {f[m].min() if m.sum() else np.nan:.4f}")

# masses from the mass function with the eclipse inclination
fm=(np.median(a1si)/np.sin(np.radians(incf)))**3*np.sin(np.radians(incf))**3/(P/365.25)**2
for M1 in (0.85,0.92,1.00):
    M2=0.5
    for _ in range(200): M2=(fm*(M1+M2)**2)**(1/3)/np.sin(np.radians(incf))
    q_=M2/M1; R1=(M1/(rho/(1+q_)/1.41))**(1/3)
    print(f"M1 {M1:.2f}: M2 {M2:.3f} Msun, rho1 {rho/(1+q_):.2f} g/cc, R1 {R1:.2f} Rsun, R2 {q[2]*R1:.2f} ± {np.sqrt(cov[2,2])*R1:.2f} Rsun; a {(M1+M2)**(1/3)*(P/365.25)**(2/3):.4f} au, a1/a {q_/(1+q_):.3f}")
print(f"mass function {fm:.4f} Msun; 2 K1 = {2*2*np.pi*np.median(a1si)*4.7406/(P/365.25)/np.sqrt(1-e0**2):.1f} km/s (Gaia rv_amplitude_robust 63.1)")
# Gaia's own conjunction against the fitted t0
Tp=rng.normal(389+g('t_periastron'),s('t_periastron'),N); Pg=rng.normal(g('period'),s('period'),N)
nup=np.pi/2-np.radians(w1)
Ep=2*np.arctan(np.sqrt((1-S['eccentricity'])/(1+S['eccentricity']))*np.tan(nup/2)); Mp=Ep-S['eccentricity']*np.sin(Ep)
tg=Tp+Mp/(2*np.pi)*Pg; n=np.round((q[0]-tg)/Pg); tg=tg+n*Pg
print("Gaia's primary conjunction nearest the s3 eclipse: offset eclipse - Gaia", pc(q[0]-tg,2), "d")
