"""A47 (HIP 1060, TIC 70858500): radii from the TESS-SPOC eclipse shapes, the apsidal drift from their times, and
what the drift needs.
Light curves: TESS-SPOC sectors 29 and 69 (10-min and 200-s; PDCSAP, quality 0) from MAST's public AWS bucket,
cached in ~/.cache/eba-tess, for the shape; for times also sector 2 (30-min SAP, as PDC fails around both
eclipses; extra light free) and QLP sector 96 (DET_FLUX, one annular transit; extra light free).
Model: two spheres with quadratic limb darkening on an eccentric orbit (radial-annulus integration over the
eclipsed disc), exposure-averaged, with a quadratic baseline per eclipse fitted linearly. Global e, cos i, R/a of
both stars, central surface-brightness ratio J, third light, both stars' limb darkening; per sector the time of
periastron and omega (omega is that of the smaller star, Gaia's component 1). The other configuration (larger star in front at the long eclipse) is fitted too.
Eclipse times: each eclipse fitted with the sector-69 model as a template, time shift and baseline free.
Apsidal terms from timing/apsidal_rates.py with the masses from Gaia's SB2 semi-amplitudes.
Needs numpy, scipy, astropy, pandas. Run from the repository root:
python3 reviews/duet-findings/masses/a47_light_curve.py  (print to masses/a47-light-curve-output.txt; writes
masses/a47-eclipse-times.csv)"""
import os, sys, urllib.request
import numpy as np, pandas as pd
from astropy.io import fits
from scipy.optimize import least_squares
sys.path.insert(0, 'reviews/duet-findings/timing')
from apsidal_rates import a_rsun, f_e, g_e, pseudo_sync, dw_gr, dw_tide, interval, dinterval_dw, t_conj

B = 'https://stpubdata.s3.amazonaws.com/'; CACHE = os.path.expanduser('~/.cache/eba-tess')
TP = '0000/0000/7085/8500/'
FILES = {2: f'mast/hlsp/tess-spoc/s0002/target/{TP}hlsp_tess-spoc_tess_phot_0000000070858500-s0002_tess_v1_lc.fits',
         29: f'mast/hlsp/tess-spoc/s0029/target/{TP}hlsp_tess-spoc_tess_phot_0000000070858500-s0029_tess_v1_lc.fits',
         69: f'mast/hlsp/tess-spoc/s0069/target/{TP}hlsp_tess-spoc_tess_phot_0000000070858500-s0069_tess_v1_lc.fits',
         96: f'mast/hlsp/qlp/s0096/{TP}hlsp_qlp_tess_ffi_s0096-0000000070858500_tess_v01_llc.fits'}
CAD = {2: 30.0, 29: 10.0, 69: 200 / 60, 96: 200 / 60}                     # minutes
ECL = {2: (1357.74, None), 29: (2105.00, 2090.13), 69: (3189.73, 3198.97), 96: (3912.88, None)}   # long (annular), short (total)
P = 24.10512                                                                 # paper's ephemeris period
K1, K2, PG = 57.14794521231478, 51.592260617494446, 24.110587813255666       # Gaia DR3 SB2 (masses/sb2-eclipsing.csv)
SEC = [29, 69]                                                               # sectors in the shape fit


def load(s, col='PDCSAP_FLUX'):
    os.makedirs(CACHE, exist_ok=True); f = os.path.join(CACHE, FILES[s].split('/')[-1])
    if not os.path.exists(f): urllib.request.urlretrieve(B + FILES[s], f)
    d = fits.open(f)[1].data; col = 'DET_FLUX' if s == 96 else col
    t, fl = np.array(d['TIME'], float), np.array(d[col], float)
    ok = np.isfinite(t) & np.isfinite(fl) & (d['QUALITY'] == 0); t, fl = t[ok], fl[ok]
    if s == 96: fe = np.full_like(fl, 1.4826 * np.median(np.abs(np.diff(fl))) / np.sqrt(2))
    else: fe = np.array(d[col + '_ERR'], float)[ok]
    m = np.median(fl); return t, fl / m, fe / m


def kepler(M, e):
    E = M.copy()
    for _ in range(30): E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return E


def blocked(d, ra, rb, u, nr=300):
    """Fraction of a limb-darkened disc (radius rb) hidden by a dark disc (radius ra) at centre separation d."""
    x = (np.arange(nr) + 0.5) / nr; rho = x * rb; dr = rb / nr; mu = np.sqrt(1 - x ** 2)
    I = 1 - u[0] * (1 - mu) - u[1] * (1 - mu) ** 2; tot = np.sum(I * 2 * np.pi * rho * dr)
    d = np.atleast_1d(d)[:, None]; r = rho[None, :]
    c = (r ** 2 + d ** 2 - ra ** 2) / (2 * r * np.maximum(d, 1e-12))
    th = np.where(c <= -1, np.pi, np.where(c >= 1, 0.0, np.arccos(np.clip(c, -1, 1))))
    return np.sum(I * 2 * r * th * dr, axis=1) / tot


def flux(t, tp, e, w, inc, rL, rS, J, uL, uS, l3):
    """rL: the star that is Gaia's component 2, rS: component 1 (omega w); radii in units of a."""
    E = kepler(np.mod(2 * np.pi * (t - tp) / P, 2 * np.pi), e)
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2)); r = 1 - e * np.cos(E)
    z = r * np.sin(nu + w) * np.sin(inc); d = r * np.sqrt(np.clip(1 - np.sin(nu + w) ** 2 * np.sin(inc) ** 2, 0, None))
    LL = rL ** 2 * (1 - uL[0] / 3 - uL[1] / 6); LS = J * rS ** 2 * (1 - uS[0] / 3 - uS[1] / 6)
    f = np.full_like(t, LL + LS); m = d < rL + rS
    if m.any():
        bh = z[m] > 0; bl = np.zeros(m.sum())
        if bh.any(): bl[bh] = LS * blocked(d[m][bh], rL, rS, uS)
        if (~bh).any(): bl[~bh] = LL * blocked(d[m][~bh], rS, rL, uL)
        f[m] -= bl
    return (f / (LL + LS) + l3) / (1 + l3)


DATA = []
for s in SEC:
    t, f, fe = load(s)
    for k, tc in enumerate(ECL[s]):
        if tc is None: continue
        w = np.abs(t - tc) < (0.95 if k == 0 else 0.75)
        DATA.append(dict(s=s, kind='long' if k == 0 else 'short', t=t[w], f=f[w], e=fe[w], tc=tc))
NAMES = ['e', 'cosi', 'rL', 'rS', 'J', 'l3', 'uL1', 'uS1', 'uL2', 'uS2']
LO = [0.3, 0, 0.005, 0.005, 0.2, -0.3, -0.5, -0.5, -0.5, -0.5]; HI = [0.6, 0.2, 0.2, 0.2, 3, 1, 1.5, 1.5, 1.5, 1.5]


def seg_model(p, dd, cad=None):
    e, cosi, rL, rS, J, l3, uL1, uS1, uL2, uS2 = p[:10]; j = SEC.index(dd['s']) if dd['s'] in SEC else SEC.index(69)
    tp, w = p[10 + 2 * j], p[11 + 2 * j]; cad = (cad or CAD[dd['s']]) / 1440; ns = max(1, int(round(cad * 1440 / 2)))
    off = (np.arange(ns) + 0.5) / ns * cad - cad / 2; tt = (dd['t'][:, None] + off[None, :]).ravel()
    return flux(tt, tp, e, w, np.arccos(cosi), rL, rS, J, (uL1, uL2), (uS1, uS2), l3).reshape(-1, ns).mean(1)


def resid(q, fix, poly=2):
    p = full(q, fix); out = []
    for dd in DATA:
        fm = seg_model(p, dd); x = dd['t'] - dd['tc']; A = np.vstack([fm * x ** j for j in range(poly + 1)]).T
        cf, *_ = np.linalg.lstsq(A / dd['e'][:, None], dd['f'] / dd['e'], rcond=None); out.append((dd['f'] - A @ cf) / dd['e'])
    return np.concatenate(out)


def full(q, fix):
    p, j = [], 0
    for i in range(10):
        if i in fix: p.append(fix[i])
        else: p.append(q[j]); j += 1
    return np.r_[p, q[j:]]


def fit(p0, fix, poly=2):
    free = [i for i in range(10) if i not in fix]
    q0 = np.r_[p0[free], p0[10:]]
    r = least_squares(resid, q0, args=(fix, poly), bounds=([LO[i] for i in free] + [-np.inf] * 2 * len(SEC), [HI[i] for i in free] + [np.inf] * 2 * len(SEC)), x_scale='jac')
    chi2 = np.sum(r.fun ** 2); cov = np.linalg.pinv(r.jac.T @ r.jac) * chi2 / (len(r.fun) - len(r.x))
    err = dict(zip([NAMES[i] for i in free], np.sqrt(np.abs(np.diag(cov)))[:len(free)]))
    return full(r.x, fix), chi2, len(r.fun), err


def start(e, w, rL, rS):
    nu = np.radians(270) - w; E = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(nu / 2), np.sqrt(1 + e) * np.cos(nu / 2))
    M = (E - e * np.sin(E)) % (2 * np.pi); p = [e, 0.002, rL, rS, 1.0, 0.0, 0.26, 0.26, 0.30, 0.30]
    for s in SEC: p += [ECL[s][0] - M / (2 * np.pi) * P, w]
    return np.array(p)


# orbit scale and masses from Gaia's SB2 (sin i = 1)
eG = 0.4417474509811853
print('A47 (HIP 1060, TIC 70858500) eclipse-shape solution on TESS-SPOC s29 and s69\n')
LDFIX = {5: 0.0, 6: 0.26, 7: 0.26, 8: 0.30, 9: 0.30}
LIN = {1: 0.0, 5: 0.0, 8: 0.30, 9: 0.30}
pa, ca, na, _ = fit(start(0.44, np.radians(69), 0.040, 0.027), LIN)
pb, cb, nb, _ = fit(start(0.44, np.radians(69), 0.027, 0.040), LIN)
print(f'configuration (central, no third light, linear limb-darkening terms free): smaller star (Gaia component 1) in front at the long eclipse chi2 {ca:.0f}; '
      f'larger star in front there chi2 {cb:.0f} (n = {na}; its limb darkening {pb[6]:.2f}, {pb[7]:.2f})')
cands = [fit(pa, {}), fit(fit(pa, LDFIX)[0], {})]                     # two routes in; the fit has nearby local minima
for k, c in enumerate(cands): print(f'   route {k + 1} to the free fit: chi2 {c[1]:.0f}, e {c[0][0]:.4f}, R/a {c[0][2]:.5f} + {c[0][3]:.5f}')
p0, c0, n0, e0 = min(cands, key=lambda c: c[1])
print(f'\nadopted fit (lower chi2), everything free: chi2 {c0:.0f} for n = {n0}')
for k in NAMES: print(f'   {k:5s} {p0[NAMES.index(k)]:.5f} +- {e0[k]:.5f}')
print('   omega (deg, per sector):', ', '.join(f's{s} {np.degrees(p0[11 + 2 * j]) % 360:.2f}' for j, s in enumerate(SEC)))
for dd in DATA:
    fm = seg_model(p0, dd); x = dd['t'] - dd['tc']; A = np.vstack([fm * x ** j for j in range(3)]).T
    cf, *_ = np.linalg.lstsq(A / dd['e'][:, None], dd['f'] / dd['e'], rcond=None); rr = dd['f'] - A @ cf
    print(f"   s{dd['s']} {dd['kind']:5s} eclipse: rms {np.std(rr) * 1e3:.2f} ppt, chi2/n {np.mean((rr / dd['e']) ** 2):.1f}")
e = p0[0]; asini = (K1 + K2) * 1e3 * PG * 86400 * np.sqrt(1 - e ** 2) / (2 * np.pi) / 6.957e8
fac = 1.0361e-7 * (1 - e ** 2) ** 1.5 * (K1 + K2) ** 2 * PG; Mc1, Mc2 = fac * K2, fac * K1
sa = asini * np.hypot(1.17, 1.16) / (K1 + K2) * 1.0
print(f'\na sin i = {asini:.2f} +- {sa:.2f} Rsun (Gaia K1 + K2, light-curve e); M sin^3 i = {Mc1:.3f} (component 1) + {Mc2:.3f} (component 2) Msun; sin i = {np.sqrt(1 - p0[1] ** 2):.6f}')
print(f'R(component 2, larger) = {p0[2] * asini:.3f} +- {p0[2] * sa:.3f} Rsun; R(component 1, smaller) = {p0[3] * asini:.3f} +- {p0[3] * sa:.3f} Rsun; '
      f'log g {4.438 + np.log10(Mc2 / (p0[2] * asini) ** 2):.3f} and {4.438 + np.log10(Mc1 / (p0[3] * asini) ** 2):.3f}')
print(f'one star giving the pair\'s light at equal temperature: R = {asini * np.sqrt(p0[2] ** 2 + p0[4] * p0[3] ** 2):.2f} Rsun (TIC radius 2.28)')

print('\nsystematics (R in Rsun on the same a sin i):')
var = [('linear baseline', dict(p=p0, fix={}, poly=1)), ('limb darkening fixed 0.26/0.30, no third light', dict(p=p0, fix=LDFIX, poly=2)),
       ('third light 0.05', dict(p=p0, fix={5: 0.05}, poly=2)), ('e fixed at Gaia 0.4417', dict(p=p0, fix={0: eG}, poly=2))]
for lab, v in var:
    pv, cv, nv, _ = fit(v['p'], v['fix'], v['poly'])
    print(f'   {lab:48s} chi2 {cv:8.0f}  R {pv[2] * asini:.3f} + {pv[3] * asini:.3f}  J {pv[4]:.3f}  e {pv[0]:.4f}')

# eclipse times with the sector-69 model as template
print('\neclipse times (mid-eclipse: the midpoint of first and fourth contact of the adopted s69 model, shifted to fit each eclipse; errors scaled by sqrt(chi2/n) where above 1):')
tg = np.linspace(3185, 3205, 400001); fg = seg_model(p0, dict(s=69, t=tg), cad=1e-3)   # reference: midpoint of first and fourth contact in s69
ref = {}
for k, (lo, hi) in {'long': (3188, 3192), 'short': (3197, 3201)}.items():
    m = (tg > lo) & (tg < hi) & (fg < 1 - 1e-6); ref[k] = 0.5 * (tg[m].min() + tg[m].max())
segs = [(dd['s'], dd['kind'], dd['t'], dd['f'], dd['e'], dd['tc']) for dd in DATA]
t2, f2, e2 = load(2, 'SAP_FLUX')            # sector 2: PDC fails around both eclipses; SAP with the dilution free
for k, tc, hw in (('long', 1357.74, 0.95), ('short', 1367.01, 0.75)):
    w2 = np.abs(t2 - tc) < hw; segs.append((2, k, t2[w2], f2[w2], e2[w2], tc))
t96, f96, e96 = load(96); w96 = np.abs(t96 - 3912.89) < 0.75; segs.append((96, 'long', t96[w96], f96[w96], e96[w96], 3912.89))
segs.sort(key=lambda z: (z[0], z[1]))
rows = []
for s, k, t, f, fe, tc in segs:
    n = np.round((tc - ref[k]) / P)
    def res(q):
        mo = seg_model(p0, dict(s=69, t=t - q[0] * 1e-3 - n * P), cad=CAD[s]); x = t - tc
        A = np.vstack([mo, mo * x, mo * x ** 2] + ([np.ones_like(mo)] if s in (2, 96) else [])).T   # extra light free in SAP and QLP
        cf, *_ = np.linalg.lstsq(A / fe[:, None], f / fe, rcond=None); return (f - A @ cf) / fe
    g = np.arange(-60, 60.1, 0.5) + (tc - ref[k] - n * P) * 1e3; g0 = g[np.argmin([np.sum(res([x]) ** 2) for x in g])]   # coarse scan, ms of a day
    r = least_squares(res, [g0], diff_step=1e-3); x0 = r.x[0]; h = 0.05            # error from the chi2 curvature (h in ms of a day)
    c0_, cp, cm = (np.sum(res([x0 + d]) ** 2) for d in (0, h, -h)); curv = (cp + cm - 2 * c0_) / h ** 2
    chi = c0_ / (len(t) - 4); er = 1e-3 * np.sqrt(2 / curv * max(chi, 1))
    T = ref[k] + n * P + r.x[0] * 1e-3
    rows.append(dict(sector=s, eclipse=('long (annular, conjunction B)' if k == 'long' else 'short (total, conjunction A)'),
                     product='QLP DET_FLUX' if s == 96 else ('TESS-SPOC SAP' if s == 2 else 'TESS-SPOC PDCSAP'), bjd_tdb_minus_2457000=round(T, 6), err_s=round(er * 86400, 1), chi2_per_point=round(chi, 2)))
    print(f'   s{s:<3d} {k:5s} {T:.5f} +- {er * 86400:.1f} s  (chi2/n {chi:.2f})')
R = pd.DataFrame(rows); R.to_csv('reviews/duet-findings/masses/a47-eclipse-times.csv', index=False)
L = R[R.eclipse.str.startswith('long')]; Tl = L.bjd_tdb_minus_2457000.values; sl = L.err_s.values / 86400
El = np.round((Tl - Tl[0]) / P); X = np.vstack([np.ones_like(El), El]).T; Wt = 1 / sl ** 2
cv = np.linalg.inv(X.T @ (X * Wt[:, None])); c = cv @ X.T @ (Wt * Tl)
print(f'   long eclipses on one period: {c[1]:.6f} +- {np.sqrt(cv[1, 1]):.6f} d; residuals ' + ', '.join(f'{v:+.0f}' for v in (Tl - X @ c) * 86400) + ' s')
S = R[R.eclipse.str.startswith('short')]
iv = []
for s in (2, 29, 69):
    ts = S[S.sector == s].bjd_tdb_minus_2457000.iloc[0]; tl = L[L.sector == s].bjd_tdb_minus_2457000.iloc[0]
    I = (tl - ts) % P; eI = np.hypot(S[S.sector == s].err_s.iloc[0], L[L.sector == s].err_s.iloc[0]); iv.append((ts, I, eI))
Ec = np.round((np.array([v[0] for v in iv]) - iv[0][0]) / P); Iv = np.array([v[1] for v in iv]) * 86400; eIv = np.array([v[2] for v in iv])
Xi = np.vstack([np.ones_like(Ec), Ec]).T; Wi = 1 / eIv ** 2; ci_cov = np.linalg.inv(Xi.T @ (Xi * Wi[:, None])); ci = ci_cov @ Xi.T @ (Wi * Iv)
dI, edI = ci[1], np.sqrt(ci_cov[1, 1]); ncyc = int(Ec[-1])
print('   short-to-long interval: ' + ', '.join(f's{s} {v[1]:.5f} d +- {v[2]:.0f} s' for s, v in zip((2, 29, 69), iv)))
print(f'   change {dI:+.2f} +- {edI:.2f} s per cycle over {ncyc} cycles ({dI * 365.25 / P / 60:+.3f} min/yr); residuals ' + ', '.join(f'{v:+.0f}' for v in Iv - Xi @ ci) +
      f' s (chi2 {np.sum(((Iv - Xi @ ci) / eIv) ** 2):.1f} for 1 dof); s29 to s69 alone {(Iv[2] - Iv[1]) / (Ec[2] - Ec[1]):+.2f} +- {np.hypot(eIv[1], eIv[2]) / (Ec[2] - Ec[1]):.2f}')
wfit = [p0[11 + 2 * SEC.index(s)] for s in (29, 69)]
print(f'   s29 to s69 from the fitted omegas: {(interval(e, wfit[1], P, "A") - interval(e, wfit[0], P, "A")) * 86400 / (Ec[2] - Ec[1]):+.2f} s per cycle')

# what the drift needs
w = np.radians(68.1); dIdw = dinterval_dw(e, w, P, 'A') * 86400
R2, R1 = p0[2] * asini, p0[3] * asini; M1, M2 = Mc1, Mc2
gr = dw_gr(P, M1, M2, e); tid = {k: dw_tide(P, M1, M2, R1, R2, e, k) for k in (0.002, 0.004, 0.006)}
print(f'\nexpected at pseudo-synchronous rotation (Omega/n = {pseudo_sync(e):.2f}), GR {gr:.3e} rad/cycle, tides {tid[0.002]:.2e}-{tid[0.006]:.2e} (k2 0.002-0.006): '
      f'{dIdw * (gr + tid[0.002]):+.2f} to {dIdw * (gr + tid[0.006]):+.2f} s per cycle')
need = dI / dIdw; eneed = edI / abs(dIdw)
print(f'measured {dI:+.2f} +- {edI:.2f} s per cycle = {need:.3e} +- {eneed:.1e} rad/cycle; excess over GR + tides {need - gr - tid[0.004]:.2e} rad/cycle '
      f'({abs(dI - dIdw * (gr + tid[0.004])) / edI:.1f} sigma)')
a = a_rsun(P, M1 + M2)
def tide_w(k2, W): return 2 * np.pi * sum(k2 * (R / a) ** 5 * (15 * f_e(e) * mo / m + g_e(e) * (1 + mo / m) * W ** 2) for R, m, mo in ((R1, M1, M2), (R2, M2, M1)))
print('rotation both stars would need for tides to supply the excess:')
for k2 in (0.004, 0.006):
    for nd in (need - 2 * eneed - gr, need + 2 * eneed - gr):
        W = np.sqrt((nd - tide_w(k2, 0)) / (tide_w(k2, 1) - tide_w(k2, 0))); vs = [W * 2 * np.pi / P * R * 695700 / 86400 for R in (R2, R1)]
        print(f'   k2 {k2}: Omega/n {W:.1f} (P_rot {P / W:.2f} d), v_eq {vs[0]:.0f} and {vs[1]:.0f} km/s')
# a third body: quadrupole precession of the inner orbit sets P_out for each m3; its light-travel effect is tested
# on all seven eclipse times (a line for each eclipse kind plus one shared sinusoid, 3 dof)
Ta = R.bjd_tdb_minus_2457000.values; sa_ = R.err_s.values; kind = R.eclipse.str.startswith('long').values.astype(float)
Ea = np.round((Ta - np.where(kind == 1, Tl[0], S.bjd_tdb_minus_2457000.values[0])) / P)
Xa = np.vstack([kind, kind * Ea, 1 - kind, (1 - kind) * Ea]).T; Wa = 1 / sa_ ** 2
def chi_lt(A, Pout_d, ph):
    y = A * np.sin(2 * np.pi * Ta / Pout_d + ph)
    cc = np.linalg.solve(Xa.T @ (Xa * Wa[:, None]), Xa.T @ (Wa * y)); return np.sum(((y - Xa @ cc) / sa_) ** 2)
print('a third body supplying the excess (quadrupole precession, coplanar, circular outer orbit: 3pi/2 q3 (P/P_out)^2 sqrt(1-e^2) per cycle);')
print('light-travel effect tested on the seven eclipse times (99%: chi2 < 11.34 for 3 dof):')
for m3 in (0.005, 0.01, 0.02, 0.05, 0.1, 0.3, 1.0):
    q = m3 / (M1 + M2 + m3); Pout = P / np.sqrt((need - gr) / (1.5 * np.pi * q * np.sqrt(1 - e ** 2)))
    a2 = ((M1 + M2 + m3) * (Pout / 365.25) ** 2) ** (1 / 3); A = a2 * q * 499.005
    phs = np.linspace(0, 2 * np.pi, 360, endpoint=False)
    frac = np.mean([chi_lt(A, Pout, ph) < 11.34 for ph in phs])
    Amax = max(max([x for x in np.geomspace(0.5, 5 * A, 300) if chi_lt(x, Pout, ph) < 11.34] or [0.0]) for ph in phs[::4]) if frac < 1 else A
    print(f'   m3 {m3:5.3f} Msun ({m3 * 1047.6:4.0f} M_Jup): P_out {Pout / 365.25:5.1f} yr, a_out {a2:4.1f} au, light-travel semi-amplitude {A:6.0f} s x sin i_out; '
          f'coplanar phases allowed {100 * frac:3.0f}%; largest amplitude allowed at the most favourable phase {Amax:5.0f} s, so sin i_out < {min(1, Amax / A):.2f}')
