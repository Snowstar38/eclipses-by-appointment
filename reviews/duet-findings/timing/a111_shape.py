"""A111 (TIC 20379300): eclipse geometry and radii from TESS, and the apsidal rate those radii allow.
Both eclipses of sector 90 (QLP SAP flux, 200 s) are fitted together with a two-sphere eclipse model (the model of
a55_apsidal.py: Keplerian orbit, quadratic limb darkening u = 0.4, 0.25 for a 5,500 K subgiant and 0.5, 0.2 for a cool
companion, P fixed at the eclipse period): e cos w, e sin w, i, R1/a, R2/a and star 2's share of the light, with a
local quadratic baseline per eclipse. Sector 36 (TESS-SPOC, 600 s) is fitted the same way as a check. With Gaia's
K1 = 24.7 +- 2.6 km/s and the TIC's 0.96 Msun for star 1, the radii and a follow, and with them the relativistic and
tidal apsidal rates (apsidal_rates.py) and the primary-to-secondary interval change they make, against the drift
measured in a111_ffi_2026.py (-2.86 +- 0.83 min per year).
Needs numpy, scipy, astropy. Run from the repository root (network: stpubdata); prints to timing/a111-shape-output.txt."""
import os, sys, urllib.request
import numpy as np
from astropy.io import fits
from scipy.optimize import least_squares, brentq
sys.path.insert(0, 'reviews/duet-findings/timing')
import a55_apsidal as M
from apsidal_rates import dw_gr, dw_tide, dinterval_dw, a_rsun

OUT = 'reviews/duet-findings/timing/'
P = 32.605738
B = 'https://stpubdata.s3.amazonaws.com/'
CACHE = os.path.expanduser('~/.cache/eba-tess')
FILES = {
    's90': ('mast/hlsp/qlp/s0090/0000/0000/2037/9300/hlsp_qlp_tess_ffi_s0090-0000000020379300_tess_v01_llc.fits', 'SAP_FLUX', 200 / 86400,
            [(3759.164, 'A'), (3770.900, 'B')]),
    's36': ('mast/hlsp/tess-spoc/s0036/target/0000/0000/2037/9300/hlsp_tess-spoc_tess_phot_0000000020379300-s0036_tess_v1_lc.fits', 'PDCSAP_FLUX', 600 / 86400,
            [(2291.906, 'A'), (2303.645, 'B')]),
}
U = ((0.4, 0.25), (0.5, 0.2))
L = []
def say(s=''):
    print(s); L.append(s); sys.stdout.flush()


def load(key):
    k, col, cad, ev = FILES[key]
    os.makedirs(CACHE, exist_ok=True); f = os.path.join(CACHE, k.split('/')[-1])
    if not os.path.exists(f):
        urllib.request.urlretrieve(B + k, f + '.part'); os.rename(f + '.part', f)
    d = fits.open(f)[1].data
    t, y, q = np.array(d['TIME'], float), np.array(d[col], float), np.array(d['QUALITY'])
    m = np.isfinite(t) & np.isfinite(y) & (q == 0)
    return t[m], y[m] / np.nanmedian(y[m])


def model(t, p, cad):
    tA, ecw, esw, inc, r1, r2, L2 = p
    n = 5 if cad > 0.004 else 3
    return np.mean([lc2(t + (j - (n - 1) / 2) / n * cad, tA, ecw, esw, inc, r1, r2, L2) for j in range(n)], axis=0)


def lc2(t, tA, ecw, esw, inc, r1, r2, L2):
    """a55_apsidal.lc with per-star limb darkening: star 1 (eclipsed at A) and star 2"""
    e = np.hypot(ecw, esw); w = np.arctan2(esw, ecw)
    nuA = np.pi / 2 - w; EA = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(nuA / 2), np.sqrt(1 + e) * np.cos(nuA / 2))
    Mm = np.mod(2 * np.pi * (t - tA) / P + EA - e * np.sin(EA), 2 * np.pi); E = Mm.copy()
    for _ in range(30): E = E - (E - e * np.sin(E) - Mm) / (1 - e * np.cos(E))
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2)); r = 1 - e * np.cos(E)
    i = np.radians(inc); x = r * np.cos(nu + w); y = r * np.sin(nu + w) * np.cos(i); z = r * np.sin(nu + w) * np.sin(i)
    d = np.hypot(x, y); f = np.ones_like(t); s1 = z > 0
    if s1.any(): f[s1] -= (1 - L2) * M.blocked(r1, r2, d[s1], *U[0])
    if (~s1).any(): f[~s1] -= L2 * M.blocked(r2, r1, d[~s1], *U[1])
    return f


def fit(key, p0, half=0.6):
    t, y = load(key); cad = FILES[key][2]
    segs = [(t[np.abs(t - tc) < half], y[np.abs(t - tc) < half], tc) for tc, _ in FILES[key][3]]
    keep = [np.ones(len(s[0]), bool) for s in segs]
    def res(x):
        out = []
        for (tt, yy, tc), k in zip(segs, keep):
            m = model(tt[k], x, cad)
            A = np.vstack([m * (tt[k] - tc) ** j for j in range(3)]).T
            out.append(A @ np.linalg.lstsq(A, yy[k], rcond=None)[0] - yy[k])
        return np.concatenate(out)
    lo = [p0[0] - 0.05, -0.6, -0.8, 80, 0.005, 0.002, 0.0]; hi = [p0[0] + 0.05, 0.6, 0.8, 90, 0.3, 0.2, 0.9]
    x = np.array(p0, float)
    for _ in range(4):
        s = least_squares(res, x, bounds=(lo, hi), x_scale=[1e-3, 1e-3, 1e-2, 0.1, 1e-3, 1e-3, 1e-2]); x = s.x
        r = s.fun; mad = 1.4826 * np.median(np.abs(r)); i0 = 0
        for j in range(len(segs)):
            n = keep[j].sum(); bad = np.where(keep[j])[0][np.abs(r[i0:i0 + n]) > 5 * mad]; i0 += n; keep[j][bad] = False
    J = s.jac; sig = np.std(s.fun); C = np.linalg.pinv(J.T @ J) * sig ** 2
    return x, np.sqrt(np.diag(C)), sig, sum(k.sum() for k in keep)


say('A111 (TIC 20379300): two-sphere fit to both eclipses')
fits_ = {}
best = None
for key in ('s90', 's36'):
    tA0 = FILES[key][3][0][0]
    cands = []
    for esw0 in (-0.4, 0.0, 0.4):
        for inc0 in (88.5, 89.7):
            for r10 in (0.03, 0.05):
                try:
                    cands.append(fit(key, [tA0, -0.19, esw0, inc0, r10, 0.012, 0.05]))
                except Exception:
                    pass
    x, ex, sig, n = min(cands, key=lambda c: c[2]); fits_[key] = (x, ex)
    e_ = np.hypot(x[1], x[2]); w_ = np.degrees(np.arctan2(x[2], x[1])) % 360
    say(f"{key}: rms {sig * 1e3:.2f} ppt over {n} points; e cos w {x[1]:+.4f} ± {ex[1]:.4f}, e sin w {x[2]:+.4f} ± {ex[2]:.4f} "
        f"(e {e_:.3f}, w {w_:.1f} deg), i {x[3]:.2f} ± {ex[3]:.2f}, R1/a {x[4]:.4f} ± {ex[4]:.4f}, R2/a {x[5]:.4f} ± {ex[5]:.4f}, "
        f"L2 {x[6]:.3f} ± {ex[6]:.3f}")
    say(f"   other local minima (rms ppt, e sin w, R1/a, R2/a): " +
        ', '.join(f"({c[2] * 1e3:.2f}, {c[0][2]:+.3f}, {c[0][4]:.4f}, {c[0][5]:.4f})" for c in sorted(cands, key=lambda c: c[2])[1:4]))

x = fits_['s90'][0]
e, w = np.hypot(x[1], x[2]), np.arctan2(x[2], x[1])
# masses from Gaia's K1 with star 1 at 0.96 Msun and the fitted inclination
K1, eK1, Pg, M1 = 24.667, 2.565, 32.5934, 0.957
fm = 1.0361e-7 * K1 ** 3 * P * (1 - 0.446 ** 2) ** 1.5
si3 = np.sin(np.radians(x[3])) ** 3
M2 = brentq(lambda m: m ** 3 * si3 / (M1 + m) ** 2 - fm, 0.01, 5)
say(f"\nGaia SB1: K1 {K1} ± {eK1} km/s, e 0.446 ± 0.053, w 114.9 deg; mass function {fm:.4f} Msun, so M2 = {M2:.2f} Msun for M1 = {M1}")
for m1 in (0.8, 0.957, 1.2):
    m2 = brentq(lambda m: m ** 3 * si3 / (m1 + m) ** 2 - fm, 0.01, 5)
    a = a_rsun(P, m1 + m2); R1, R2 = x[4] * a, x[5] * a
    gr = np.degrees(dw_gr(P, m1, m2, e)) * 365.25 / P
    dI = dinterval_dw(e, w, P, 'A') * 1440
    s = f"  M1 {m1:.2f}, M2 {m2:.2f}: a {a:.1f} Rsun, R1 {R1:.2f}, R2 {R2:.2f} Rsun; GR {gr * 1e3:.2f} mdeg/yr"
    for k2 in (0.002, 0.004, 0.006):
        td = np.degrees(dw_tide(P, m1, m2, R1, R2, e, k2)) * 365.25 / P
        s += f"; k2 {k2}: tides {td * 1e3:.2f}, interval {(np.radians(gr + td)) * dI:+.3f} min/yr"
    say(s)
    # radius star 1 would need for tides alone to make the measured drift, k2 = 0.006
    need = -2.86 / dI
    def f(R):
        return np.radians(gr + np.degrees(dw_tide(P, m1, m2, R, R2, e, 0.006)) * 365.25 / P) - need
    try:
        Rn = brentq(f, 0.5, 30)
        say(f"     tides make -2.86 min/yr only with R1 = {Rn:.1f} Rsun (k2 = 0.006), {Rn / R1:.1f} times the fitted radius")
    except ValueError:
        say("     no R1 below 30 Rsun makes -2.86 min/yr")
dI = dinterval_dw(e, w, P, 'A') * 1440
wd = -2.86 / dI; ewd = 0.83 / abs(dI)
say(f"\nThe measured drift -2.86 ± 0.83 min/yr is w-dot = {np.degrees(wd) * 1e3:.1f} ± {np.degrees(ewd) * 1e3:.1f} mdeg/yr "
    f"(apsidal period {360 / np.degrees(wd):.0f} yr) for the fitted e and w (d interval / d w = {dI:.1f} min per radian)")
open(OUT + 'a111-shape-output.txt', 'w').write('\n'.join(L) + '\n')
