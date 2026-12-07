"""TIC 313323494: the one APOGEE DR17 visit (2M14183634+4849565, JD 2458583.89025) against the Roche model of
tic313323494_roche.py and the Gaia DR4 epoch velocities.

1. Velocity. The DR4 epoch RVs (reviews/2026-12-04-fable51-dec4-asks/rv/TIC313323494.csv, BTJD = obs_time_rv - 1802.5)
   fitted on the eclipse ephemeris (circular, K1, gamma, conjunction shift, with a jitter term that brings reduced chi2
   to 1) give the giant's velocity at the APOGEE epoch; the companion moves at -K1/q. A blend of the two lines shifts
   the composite velocity toward the companion by about its weight in the cross-correlation, so the measured offset
   bounds that weight (two sigma), and the companion's H-band light share caps it.
2. Line width. APOGEE's cross-correlation FWHM (rv_ccfwhm) against the template's autocorrelation FWHM (rv_autofwhm):
   the CCF is the autocorrelation convolved with the rotational broadening of the star, so the vsini that turns one
   width into the other is a measurement. The Roche model predicts the giant's synchronous vsini = 2 pi R1 sin i / P
   with no free parameter (tides synchronise a giant filling 94% of its lobe). Kernel: Gray's rotation profile with
   linear limb darkening u (0.45 in H; 0.3 and 0.6 as systematics), optional radial-tangential macroturbulence
   approximated as a Gaussian of FWHM 1.66 x zeta, plus the companion's lines at their predicted offset and weight.
Run from the repository root: python3 reviews/duet-findings/yield/apogee_313323494_check.py
(writes apogee-313323494-check-output.txt; a few seconds)."""
import os, json, numpy as np, pandas as pd
from scipy.optimize import least_squares, brentq

HERE = 'reviews/duet-findings/yield'
OUT = []
def P_(s): print(s); OUT.append(s)

A = json.load(open(os.path.join(HERE, 'apogee-313323494.json')))
T_APO = A['visit']['jd'] - 2457000.0
V_APO, EV_APO = A['visit']['vhelio'], A['visit']['vrelerr']
ch = pd.read_csv(os.path.join(HERE, 'tic313323494-roche-chain.csv'))
DR4 = dict(P=25.366597, K1=68.1091, eK1=0.2887, e=0.010276)
rng = np.random.default_rng(3)

def physical(r1, r2, inc, q, K1, e=DR4['e'], P=DR4['P']):
    a1 = K1*1e3*P*86400*np.sqrt(1 - e**2)/(2*np.pi)/np.sin(np.radians(inc))
    a = a1*(1 + q)/q
    return r1*a/6.957e8, r2*a/6.957e8

# ---- 1. velocity at the APOGEE epoch
d = pd.read_csv('reviews/2026-12-04-fable51-dec4-asks/rv/TIC313323494.csv')
t = d.obs_time_rv.values - 1802.5; v = d.radial_velocity.values; ev = d.radial_velocity_error.values
Tm, Pm = ch.T0.median(), ch.P.median()
def vg(p, tt): return p[1] + p[0]*np.sin(2*np.pi*(tt - Tm - p[2])/Pm)      # giant in front at phase 0, receding at 0.25
def fit(jit):
    s = least_squares(lambda p: (v - vg(p, t))/np.hypot(ev, jit), [68, -45, 0])
    return s, np.sum(s.fun**2)/(len(t) - 3)
jit = 0.0
if fit(0)[1] > 1: jit = brentq(lambda j: fit(j)[1] - 1, 0, 10)
s, _ = fit(jit)
cov = np.linalg.inv(s.jac.T @ s.jac)
P_(f'DR4 epoch RVs ({len(t)}): K1 {s.x[0]:.2f}, gamma {s.x[1]:.2f}, conjunction shift {s.x[2]*24:+.2f} h, jitter {jit:.2f} km/s')
ph = ((T_APO - Tm - s.x[2])/Pm) % 1
draws = rng.multivariate_normal(s.x, cov, 4000)
vgi = np.array([vg(p, T_APO) for p in draws])
q = ch.q.values[rng.integers(0, len(ch), 4000)]
vco = draws[:, 1] - draws[:, 0]/q*np.sin(2*np.pi*(T_APO - Tm - draws[:, 2])/Pm)
P_(f'APOGEE epoch BTJD {T_APO:.4f}: orbital phase {ph:.4f} from the giant\'s inferior conjunction (0.5 = companion in front)')
P_(f'  predicted giant {np.median(vgi):.2f} +- {np.std(vgi):.2f}, companion {np.median(vco):.2f} +- {np.std(vco):.2f}, '
   f'separation {np.median(vgi - vco):.1f} km/s')
P_(f'  APOGEE vhelio {V_APO:.2f} +- {EV_APO:.2f}: minus predicted giant {V_APO - np.median(vgi):+.2f} +- {np.hypot(np.std(vgi), EV_APO):.2f} km/s')
w = (V_APO - np.median(vgi))/(np.median(vco) - np.median(vgi))
P_(f'  a pure two-line blend would put {w:.3f} of the CCF weight on the companion')

# companion share of the H-band light (blackbodies at 1.65 um, radii from the chain, model temperatures)
def bb(T, lam=1.65e-6): return 1/np.expm1(6.626e-34*2.998e8/(lam*1.381e-23*T))
T1, T2 = 4873.0, 5888.0
R1, R2 = physical(ch.r1.values, ch.r2.values, ch.inc.values, ch.q.values, DR4['K1'])
fH = R2**2*bb(T2)/(R1**2*bb(T1) + R2**2*bb(T2))
P_(f'  companion share of H-band light (blackbody, {T1:.0f}/{T2:.0f} K, chain radii): {np.median(fH):.3f}; '
   f'its lines are weaker per unit light at {T2:.0f} K, so this is the most weight it can carry')

# ---- 2. line width
vs_pred = 2*np.pi*R1*6.957e5*np.sin(np.radians(ch.inc.values))/(Pm*86400)
v2_pred = 2*np.pi*R2*6.957e5*np.sin(np.radians(ch.inc.values))/(Pm*86400)
P_(f'synchronous vsini predicted by the Roche model: giant {np.median(vs_pred):.2f} +- {np.std(vs_pred):.2f}, '
   f'companion {np.median(v2_pred):.1f} km/s (volume-equivalent radii; the giant\'s width across the line of sight '
   f'near conjunction is about 3% smaller)')

X = np.linspace(-150, 150, 6001); dx = X[1] - X[0]
def gauss(f): sg = f/2.3548; return np.exp(-0.5*(X/sg)**2)
def rot(vs, u):
    if vs < 1e-3: k = np.zeros_like(X); k[len(X)//2] = 1; return k
    y = np.clip(1 - (X/vs)**2, 0, None)
    return (2*(1 - u)*np.sqrt(y) + 0.5*np.pi*u*y)
def fwhm(p):
    p = p/p.max(); i = np.where(p >= 0.5)[0]
    def cross(a, b): return X[a] + (0.5 - p[a])*(X[b] - X[a])/(p[b] - p[a])
    return cross(i[-1], i[-1] + 1) - cross(i[0] - 1, i[0])
def ccf(vs, auto, u=0.45, zeta=0.0, wc=0.0, dv=0.0, vs2=0.0):
    base = gauss(auto)
    if zeta > 0: base = np.convolve(base, gauss(1.66*zeta), 'same')
    g = np.convolve(base, rot(vs, u), 'same')
    if wc > 0:
        c = np.convolve(base, rot(vs2, u), 'same'); c = np.interp(X - dv, X, c)
        g = (1 - wc)*g/g.sum() + wc*c/c.sum()
    return fwhm(g)
def solve(obs, auto, **k): return brentq(lambda vs: ccf(vs, auto, **k) - obs, 0.5, 45)
dv = np.median(vco - vgi)
# the companion's CCF weight: the velocity bounds it (two sigma on the offset from the giant), the H light caps it
wV = (abs(V_APO - np.median(vgi)) + 2*np.hypot(np.std(vgi), EV_APO))/abs(dv)
wH = float(min(wV, np.median(fH)))
P_(f'companion CCF weight allowed by the velocity (2 sigma): {wV:.3f}; used below: {wH:.3f}')
for lab, obs, auto in [('combined spectrum', A['star']['rv_ccfwhm'], A['star']['rv_autofwhm']),
                       ('visit spectrum', A['visit']['ccfwhm'], A['visit']['autofwhm'])]:
    P_(f'{lab}: CCF FWHM {obs:.2f} against autocorrelation {auto:.2f} km/s')
    rows = [('giant alone, u 0.45', {}), ('u 0.30', dict(u=0.3)), ('u 0.60', dict(u=0.6)),
            ('macroturbulence 5 km/s', dict(zeta=5.0)),
            (f'companion lines at {dv:+.1f} km/s, weight {wH:.2f}, vsini {np.median(v2_pred):.0f}', dict(wc=wH, dv=dv, vs2=float(np.median(v2_pred)))),
            ('companion + macroturbulence 5 km/s', dict(wc=wH, dv=dv, vs2=float(np.median(v2_pred)), zeta=5.0))]
    for rl, k in rows:
        vs = solve(obs, auto, **k)
        P_(f'  {rl}: vsini {vs:.1f} km/s (model {np.median(vs_pred):.1f}; ratio {vs/np.median(vs_pred):.2f})')
    P_(f'  width the giant\'s predicted vsini gives: {ccf(float(np.median(vs_pred)), auto):.1f} km/s (no macroturbulence, no companion); '
       f'{ccf(float(np.median(vs_pred)), auto, zeta=5.0, wc=wH, dv=dv, vs2=float(np.median(v2_pred))):.1f} km/s (both)')
    P_(f'  two unbroadened lines {abs(dv):.1f} km/s apart at weight {wH:.2f}: FWHM {ccf(0.0, auto, wc=wH, dv=dv):.1f} km/s')

# radius the width implies, and the mass ratio that radius needs at fixed r1 = R1/a and i
P_('radius implied by the measured vsini (R = vsini P / (2 pi sin i)):')
for lab, obs, auto in [('combined', A['star']['rv_ccfwhm'], A['star']['rv_autofwhm']), ('visit', A['visit']['ccfwhm'], A['visit']['autofwhm'])]:
    out = []
    for k in [dict(zeta=0.0), dict(zeta=5.0, wc=wH, dv=dv, vs2=float(np.median(v2_pred)))]:
        vs = solve(obs, auto, **k)
        out.append(vs*Pm*86400/(2*np.pi*np.sin(np.radians(ch.inc.median())))/6.957e5)
    P_(f'  {lab}: {out[0]:.1f} Rsun (giant alone) to {out[1]:.1f} Rsun (companion + macroturbulence), model {np.median(R1):.1f} Rsun')

# mass ratio the measured vsini would need for a synchronous giant at the model's lobe filling (Eggleton lobe):
# vsini = K1 (1 + q)/q * fill * rL(1/q), q = M2/M1 as in the Roche model
def eggleton(x): return 0.49*x**(2/3)/(0.6*x**(2/3) + np.log(1 + x**(1/3)))
fill = 0.9356; K1 = DR4['K1']*np.sqrt(1 - DR4['e']**2)
def vs_q(qq): return K1*(1 + qq)/qq*fill*eggleton(1/qq)
P_(f'synchronous vsini against q at fill {fill}: ' + ', '.join(f'q {qq}: {vs_q(qq):.1f}' for qq in [3, 4, 4.66, 5.5, 8.07]))
for vs in [23.0, 24.4]:
    P_(f'  vsini {vs} km/s needs q {brentq(lambda qq: vs_q(qq) - vs, 1.0, 20):.2f}')

open(os.path.join(HERE, 'apogee-313323494-check-output.txt'), 'w').write('\n'.join(OUT) + '\n')
