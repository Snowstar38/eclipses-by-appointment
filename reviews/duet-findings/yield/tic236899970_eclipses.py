"""TIC 236899970 (Gaia DR3 2244570219794054144): a 13 Rsun red giant on Gaia DR3's 42.78-d SB1 orbit that totally occults
its companion at Gaia's conjunction B and is transited by it at conjunction A.
Light curves: QLP SAP_FLUX, every sector <= 98 on the public bucket (the conjunction-dip scan's loader and cache), 30-min
bins, quality 0. Each eclipse window (+-4 d around the event times from longbox-robust-events.csv, extended to every
eclipse on the fitted ephemeris that the data cover) gets a quadratic baseline fitted outside +-1.9 d and divided out.
The detrended windows are fitted together with ellc: a limb-darkened sphere for the giant (star 1) and one for the
companion. The quadratic baseline also takes out the giant's slow tidal shape, so the windows cannot fix R1/a alone (left
free it runs to the bound and gives masses below 0.5 Msun). R1/a is therefore held at the photometric radius over a, with a
from Kepler's law for a trial giant mass M1 (1.2, 1.6, 2.0 Msun) and M2 from Gaia's mass function at the fitted inclination;
R2/a, i, the surface-brightness ratio, sqrt(e) cos(omega) (the A-to-B timing) and the ephemeris are free.
Run from the repository root: python3 reviews/duet-findings/yield/tic236899970_eclipses.py
(writes tic236899970-eclipses-output.txt and tic236899970-eclipse-times.csv)."""
import os, sys, numpy as np, pandas as pd, warnings
from scipy.optimize import least_squares
import ellc
warnings.filterwarnings('ignore')
HERE = 'reviews/duet-findings/yield'; sys.path.insert(0, HERE)
from conjunction_dips import files, load
TIC = 236899970; OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)
g = pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv').query('tic == @TIC').iloc[0]
L = pd.read_csv(os.path.join(HERE, 'giant-long-box.csv')).drop_duplicates('tic').set_index('tic').loc[TIC]
T, F, S = load(files(TIC, g.ra, g.dec))
K1, Pg, eg = g.semi_amplitude_primary, g.period, g.eccentricity
fm = 1.0361e-7*K1**3*Pg*(1 - eg**2)**1.5
P_(f'TIC {TIC}: G {g.phot_g_mean_mag:.2f}, BP-RP {g.bp_rp:.2f}, parallax {g.parallax:.3f} mas; Gaia DR3 SB1 P {Pg:.4f} +- {g.period_error:.4f} d, '
   f'e {eg:.3f}, K1 {K1:.2f} km/s, significance {g.significance:.0f}; f(M) {fm:.4f} Msun; photometric R1 {L.R1} Rsun; '
   f'QLP sectors {sorted(set(int(s) for s in S))}')
E = pd.read_csv(os.path.join(HERE, 'longbox-robust-events.csv')).query('tic == @TIC and kind in ["A", "B"] and dchi2 > 300 and rms_ppt < 2.5')
Bv = E[(E.kind == 'B') & (E.dchi2 > 2000)]
n = np.round((Bv.tc - Bv.tc.iloc[0])/Pg).values; c = np.polyfit(n, Bv.tc.values, 1)
P0, TB = c[0], c[1]; TA = TB - 0.5*P0

def windows(t0s, hw=4.0, hin=1.9):
    X, R, K = [], [], []
    for t0 in t0s:
        u = T - t0; w = np.abs(u) < hw; o = w & (np.abs(u) > hin)
        if w.sum() < 200 or (u[o] < 0).sum() < 40 or (u[o] > 0).sum() < 40 or len(np.unique(S[w])) > 1: continue
        if np.max(np.diff(np.concatenate([[-hin], np.sort(u[np.abs(u) < hin]), [hin]]))) > 0.3: continue
        cc = np.polyfit(u[o], F[o], 2); r = F[w]/np.polyval(cc, u[w]); oo = np.abs(u[w]) > hin
        sw = 1.4826*np.median(np.abs(r[oo] - np.median(r[oo])))
        if sw > 0.004: continue
        X.append(T[w]); R.append(r); K.append(np.full(w.sum(), sw))
    return X, R, K
nn = np.arange(int((T.min() - TA)/P0) - 1, int((T.max() - TA)/P0) + 2)
XA, RA, KA = windows(TA + nn*P0); XB, RB, KB = windows(TB + nn*P0)
P_(f'windows with full coverage and out-of-eclipse scatter below 4 ppt: {len(XA)} at A (transit; scatter ' + ', '.join(f"{k[0]*1e3:.2f}" for k in KA) + f' ppt), {len(XB)} at B (occultation; ' + ', '.join(f"{k[0]*1e3:.2f}" for k in KB) + ' ppt)')
X = np.concatenate(XA + XB); R = np.concatenate(RA + RB); sig = np.concatenate(KA + KB)

def model(p, x=X):
    r1, r2, inc, sb, fc, P, t0 = p
    return ellc.lc(x, radius_1=r1, radius_2=r2, sbratio=sb, incl=inc, t_zero=t0, period=P, f_c=fc, f_s=0.0,
                   shape_1='sphere', shape_2='sphere', ld_1='quad', ldc_1=[0.55, 0.18], ld_2='quad', ldc_2=[0.40, 0.25],
                   grid_1='default', grid_2='default')
def mass_geom(M1, inc):
    M2 = 0.5
    for _ in range(60): M2 = (fm*(M1 + M2)**2/np.sin(np.radians(inc))**3)**(1/3)
    a = 215.03*((M1 + M2)*(P0/365.25)**2)**(1/3)
    return M2, a
def fit(r1):
    best = None
    for inc in (84.0, 87.0, 89.9):
        for sb in (0.5, 2.0):
            p0 = [0.015, inc, sb, 0.0, P0, TA]
            f = lambda p: (model([r1] + list(p)) - R)/sig
            try: s = least_squares(f, p0, bounds=([0.002, 70, 0.0, -0.3, P0 - 0.01, TA - 0.5], [0.06, 90, 10.0, 0.3, P0 + 0.01, TA + 0.5]),
                                   x_scale=[0.001, 1, 0.05, 0.01, 1e-4, 0.01], diff_step=1e-4)
            except Exception: continue
            if best is None or s.cost < best.cost: best = s
    return best
bf = None
for r1g in (0.15, 0.20, 0.25):
    for incg in (85.0, 88.0, 89.9):
        for sbg in (1.0, 4.0):
            try: s_ = least_squares(lambda p: (model(p) - R)/sig, [r1g, 0.012, incg, sbg, 0.0, P0, TA],
                                    bounds=([0.08, 0.002, 70, 0.0, -0.3, P0 - 0.01, TA - 0.5], [0.4, 0.06, 90, 12.0, 0.3, P0 + 0.01, TA + 0.5]),
                                    x_scale=[0.01, 0.001, 1, 0.05, 0.01, 1e-4, 0.01], diff_step=1e-4)
            except Exception: continue
            if bf is None or s_.cost < bf.cost: bf = s_
x = bf.x; red = 2*bf.cost/(len(X) - len(x)); er = np.sqrt(np.diag(np.linalg.inv(bf.jac.T@bf.jac))*max(1, red))
XF = x.copy(); r1, r2, inc, sb, fc, P, t0 = x; fmod = model(x); ph = ((X - t0)/P + 0.25) % 1 - 0.25; mA = np.abs(ph) < 0.05; mB = np.abs(ph - 0.5) < 0.05
T14 = P/np.pi*np.arcsin(min(1, np.sqrt(max(0, (r1 + r2)**2 - np.cos(np.radians(inc))**2))/np.sin(np.radians(inc))))
T23 = P/np.pi*np.arcsin(np.sqrt(max(0, (r1 - r2)**2 - np.cos(np.radians(inc))**2))/np.sin(np.radians(inc)))
P_(f'free geometry: chi2 {2*bf.cost:.1f} (dof {len(X) - len(x)}); R1/a {r1:.4f} +- {er[0]:.4f}, R2/a {r2:.5f} +- {er[1]:.5f} (R2/R1 {r2/r1:.4f}), '
   f'i {inc:.2f} +- {er[2]:.2f} deg (b {np.cos(np.radians(inc))/r1:.2f}), sb {sb:.2f} +- {er[3]:.2f}, e cos w {fc*abs(fc):+.5f}, '
   f'P {P:.5f} +- {er[5]:.5f} d ({(P - Pg)/np.hypot(er[5], g.period_error):+.1f} sigma from Gaia), T0 {t0:.4f} +- {er[6]:.4f}; '
   f'transit {1e3*(1 - fmod[mA].min()):.2f} ppt, occultation {1e3*(1 - fmod[mB].min()):.2f} ppt, companion light share {1 - 1/(1 + sb*(r2/r1)**2):.4f}, '
   f'T14 {24*T14:.1f} h, T23 {24*T23:.1f} h')
for M1 in (0.8, 1.2, 1.6, 2.0):
    M2, a = mass_geom(M1, inc)
    P_(f'  M1 {M1:.1f}: M2 {M2:.2f}, a {a:.1f} Rsun, R1 {r1*a:.1f} Rsun, R2 {r2*a:.2f} Rsun')
P_('R1/a held (photometric) over a from Kepler, with M2 from the mass function at the fitted inclination; free: R2/a, i, '
   'surface-brightness ratio, sqrt(e) cos w, P, T0')
RES = []
for M1 in (1.2, 1.6, 2.0):
    M2, a = mass_geom(M1, 88.0); r1 = L.R1/a
    for _ in range(2):
        b_ = fit(r1); M2, a = mass_geom(M1, b_.x[1]); r1 = L.R1/a
    b_ = fit(r1); x = b_.x; red = 2*b_.cost/(len(X) - len(x)); er = np.sqrt(np.diag(np.linalg.inv(b_.jac.T@b_.jac))*red)
    r2, inc, sb, fc, P, t0 = x
    fmod = model([r1] + list(x)); ph = ((X - t0)/P + 0.25) % 1 - 0.25; mA = np.abs(ph) < 0.05; mB = np.abs(ph - 0.5) < 0.05
    T14 = P/np.pi*np.arcsin(min(1, np.sqrt(max(0, (r1 + r2)**2 - np.cos(np.radians(inc))**2))/np.sin(np.radians(inc))))
    T23 = P/np.pi*np.arcsin(np.sqrt(max(0, (r1 - r2)**2 - np.cos(np.radians(inc))**2))/np.sin(np.radians(inc)))
    P_(f'M1 {M1:.1f}: M2 {M2:.2f} Msun, a {a:.1f} Rsun, R1/a {r1:.4f}; chi2 {2*b_.cost:.1f} (dof {len(X) - len(x)}); R2/a {r2:.5f} +- {er[0]:.5f} '
       f'(R2 {r2*a:.2f} +- {er[0]*a:.2f} Rsun, R2/R1 {r2/r1:.4f}), i {inc:.2f} +- {er[1]:.2f} deg (b {np.cos(np.radians(inc))/r1:.2f}), '
       f'sb {sb:.2f} +- {er[2]:.2f}, e cos w {fc*abs(fc):+.5f}, P {P:.5f} +- {er[4]:.5f} d ({(P - Pg)/np.hypot(er[4], g.period_error):+.1f} sigma from Gaia), '
       f'T0 {t0:.4f} +- {er[5]:.4f}; transit {1e3*(1 - fmod[mA].min()):.2f} ppt, occultation {1e3*(1 - fmod[mB].min()):.2f} ppt, '
       f'companion light share {1 - 1/(1 + sb*(r2/r1)**2):.4f}, T14 {24*T14:.1f} h, T23 {24*T23:.1f} h')
    RES.append((2*b_.cost, M1, r1, x))
P_(f'held at the photometric radius the best chi2 is {min(z[0] for z in RES):.1f}, against {2*bf.cost:.1f} with R1/a free')
r1, r2, inc, sb, fc, P, t0 = XF
P_('event times on the free-geometry model:')
for lab, tt, rr, kk in (('A', XA, RA, KA), ('B', XB, RB, KB)):
    rows = []
    for xx, yy, sgw in zip(tt, rr, kk):
        c0 = t0 + (0 if lab == 'A' else 0.5*P) + np.round((xx.mean() - t0 - (0 if lab == 'A' else 0.5*P))/P)*P
        s = least_squares(lambda q: (model([r1, r2, inc, sb, fc, P, t0 + q[0]], xx) - yy)/sgw, [0.0], bounds=([-0.3], [0.3]), diff_step=1e-4)
        e_ = np.sqrt(np.linalg.inv(s.jac.T@s.jac)[0, 0]*max(1, 2*s.cost/(len(xx) - 1)))
        rows.append(dict(kind=lab, t_btjd=round(c0 + s.x[0], 5), err_d=round(e_, 5), sector=int(S[np.argmin(np.abs(T - c0))]),
                         O_minus_C_min=round(s.x[0]*1440, 1)))
    d = pd.DataFrame(rows); P_(f'{lab} times: ' + ', '.join(f's{r.sector} {r.t_btjd:.4f} ({r.O_minus_C_min:+.0f} +- {r.err_d*1440:.0f} min)' for r in d.itertuples()))
    d.to_csv(os.path.join(HERE, 'tic236899970-eclipse-times.csv'), mode='w' if lab == 'A' else 'a', header=(lab == 'A'), index=False)
open(os.path.join(HERE, 'tic236899970-eclipses-output.txt'), 'w').write('\n'.join(OUT) + '\n')
