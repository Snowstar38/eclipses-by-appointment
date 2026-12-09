"""R776 (TIC 378411251): a 3.19-d eclipse present in TESS sectors 63-64 (2023) and absent in 10-11 (2019), 36-37 (2021)
and 90 (2025).

Light: QLP SAP flux (MAST's public bucket, qlp_lc.py), quality 0, over a running 2-d median. Per sector: the deepest
1.5-h box folded on 3.19139 d at every phase (0.01-d steps), and the deepest single 1.5-h box anywhere. Per eclipse in
sectors 63-64: a symmetric trapezoid (centre, depth, total duration, ingress) on a linear baseline over +-0.4 d; a line
through the centres gives the period and epoch; the mean depth and duration per sector. Upper limits elsewhere: the
fold depth on that ephemeris (and its best within +-0.4 d, which covers the period's error over the gap) with the
scatter of the same box at random phases. Gaia's orbit (DR3 SB1 and DR4 AstroSpectroSB1) is printed for the geometry.

Run from the repository root: python3 reviews/duet-findings/triples/r776_switch.py
Needs numpy, scipy (network). Writes r776-switch-output.txt."""
import os, sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, 'reviews/duet-findings/ffi-pixels'); import qlp_lc as Q
TIC, P0, OUT = 378411251, 3.19139, []
def P_(s=''): print(s, flush=True); OUT.append(s)


def lc(s):
    d = Q.read(Q.fetch(s, TIC)); ok = (d['QUALITY'] == 0) & np.isfinite(d['SAP_FLUX']) & (d['SAP_FLUX'] > 0)
    t, f = d['TIME'][ok], d['SAP_FLUX'][ok]/np.nanmedian(d['SAP_FLUX'][ok])
    tr = np.array([np.median(f[np.abs(t - x) < 1]) for x in t]); return t, f/tr - 1


def trap(x, tc, dep, T, Ti):
    a = np.abs(x - tc); f = np.zeros_like(x); f[a <= T/2 - Ti] = dep
    g = (a > T/2 - Ti) & (a < T/2); f[g] = dep*(T/2 - a[g])/Ti; return -f


SEC = [10, 11, 36, 37, 63, 64, 90]
L = {s: lc(s) for s in SEC}
P_('Per sector, 1.5-h box folded on 3.19139 d at every phase; deepest single 1.5-h box:')
for s in SEC:
    t, y = L[s]; best = (0, 0)
    for c in np.arange(0, P0, 0.01):
        x = ((t - t[0] - c)/P0 + .5) % 1 - .5; m = np.abs(x*P0) < 0.03125
        if m.sum() > 5: best = max(best, (-1e3*y[m].mean(), c))
    sb = [(-1e3*y[np.abs(t - c) < 0.03125].mean(), c) for c in np.arange(t.min() + .1, t.max() - .1, 0.02) if (np.abs(t - c) < 0.03125).sum() > 2]
    P_(f'  s{s}: BTJD {t.min():.1f}-{t.max():.1f}, rms {1e3*np.std(y):.2f} ppt; fold best {best[0]:.2f} ppt; single box best {max(sb)[0]:.1f} ppt at {max(sb)[1]:.2f}')

# eclipses in 63-64
ev = []
for s in (63, 64):
    t, y = L[s]
    t0g = 3027.34; ns = np.arange(np.ceil((t.min() - t0g)/P0), np.floor((t.max() - t0g)/P0) + 1)
    for n in ns:
        c = t0g + n*P0; w = np.abs(t - c) < 0.4
        if w.sum() < 100 or (np.abs(t[w] - c) < 0.05).sum() < 20: continue
        tt, yy = t[w], y[w]
        def res(p): return yy - (p[4] + p[5]*(tt - c) + trap(tt, *p[:4]))
        r = least_squares(res, [c, 0.012, 0.07, 0.02, 0, 0], bounds=([c - .1, 0, .02, .003, -1, -1], [c + .1, .1, .3, .15, 1, 1]))
        J = r.jac; cov = np.linalg.pinv(J.T @ J)*np.sum(r.fun**2)/(len(yy) - 6); e = np.sqrt(np.diag(cov))
        ev.append((s, int(n), r.x[0], e[0], 1e3*r.x[1], 1e3*e[1], 24*r.x[2], 24*r.x[3]))
P_(); P_('Eclipses in sectors 63-64 (trapezoid on a linear baseline):')
for s, n, tc, etc, d, ed, T, Ti in ev: P_(f'  s{s} n {n:+d}: BTJD {tc:.4f} +- {etc:.4f}, {d:.1f} +- {ed:.1f} ppt, T14 {T:.2f} h, ingress {Ti:.2f} h')
ev = np.array([e[1:] for e in ev]); w = 1/ev[:, 2]**2
A = np.vstack([np.ones(len(ev)), ev[:, 0]]).T; Aw = A*np.sqrt(w)[:, None]
cf, *_ = np.linalg.lstsq(Aw, ev[:, 1]*np.sqrt(w), rcond=None); cv = np.linalg.inv(Aw.T @ Aw); res = ev[:, 1] - A @ cf
chi = np.sum(res**2*w)/(len(ev) - 2); cv *= max(chi, 1)
T0, P = cf; eT0, eP = np.sqrt(np.diag(cv))
P_(f'  line: T0 = BTJD {T0:.5f} +- {eT0:.5f}, P = {P:.6f} +- {eP:.6f} d; rms {1440*np.std(res):.1f} min, chi2/dof {chi:.2f}')
for s in (63, 64):
    pass
ss = np.array([63 if t < 3040 else 64 for t in ev[:, 1]])
for s in (63, 64):
    k = ss == s; wd = 1/ev[k, 4]**2
    P_(f'  s{s}: {k.sum()} eclipses, mean depth {np.sum(ev[k, 3]*wd)/wd.sum():.1f} +- {1/np.sqrt(wd.sum()):.1f} ppt, median T14 {np.median(ev[k, 5]):.2f} h')
dd = ev[:, 3]; tt = ev[:, 1]; wd = 1/ev[:, 4]**2
A = np.vstack([np.ones(len(tt)), tt - tt.mean()]).T; Aw = A*np.sqrt(wd)[:, None]
c2, *_ = np.linalg.lstsq(Aw, dd*np.sqrt(wd), rcond=None); cv2 = np.linalg.inv(Aw.T @ Aw)
r2 = dd - A @ c2; ch2 = np.sum(r2**2*wd)/(len(dd) - 2); cv2 *= max(ch2, 1)
P_(f'  depth trend over the two sectors: {c2[1]:+.3f} +- {np.sqrt(cv2[1, 1]):.3f} ppt/d (chi2/dof {ch2:.2f})')

P_(); P_('Upper limits on that ephemeris elsewhere (1.5-h box, fold; best within +-0.4 d; random-phase scatter):')
rng = np.random.default_rng(1)
for s in SEC:
    t, y = L[s]
    def fold(dt):
        x = ((t - T0 - dt)/P + .5) % 1 - .5; m = np.abs(x*P) < 0.03125; return -1e3*y[m].mean() if m.sum() > 5 else np.nan
    d0 = fold(0); dbest = np.nanmax([fold(dt) for dt in np.arange(-0.4, 0.41, 0.01)])
    rnd = np.array([fold(dt) for dt in rng.uniform(0.6, P - 0.6, 200)]); n_ = round((t.mean() - T0)/P)
    sig = abs(n_)*eP
    P_(f'  s{s} (cycle {n_:+d}, timing error {24*sig:.1f} h): {d0:+.2f} ppt at the ephemeris, best {dbest:+.2f} within +-0.4 d; random sd {np.nanstd(rnd):.2f} ppt')

P_()
P_('Gaia: DR3 SB1 P 58.9774 +- 0.0492 d, e 0.279 +- 0.028, K1 38.52 +- 0.64 km/s; DR4 AstroSpectroSB1 P 58.9900 +- 0.0179 d, '
   'e 0.282, inclination 85.97 +- 9.23 deg (reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_two_body_orbit.csv, '
   'reviews/2026-12-08-errata-run98-asks/dr4-orbits.csv).')
open('reviews/duet-findings/triples/r776-switch-output.txt', 'w').write('\n'.join(OUT) + '\n')

# eclipse timing against the outer orbit
P_()
P_('Eclipse times against a line, and a line plus one sinusoid at Gaia DR4 period 58.990 d:')
good = ev[:, 2] < 0.01
n, tc, etc = ev[good, 0], ev[good, 1], ev[good, 2]
A = np.vstack([np.ones(len(n)), n]).T; cf, *_ = np.linalg.lstsq(A/etc[:, None], tc/etc, rcond=None); oc = tc - A @ cf
Po = 58.990; ph = 2*np.pi*tc/Po
B = np.vstack([np.ones(len(n)), n, np.cos(ph), np.sin(ph)]).T; cb, *_ = np.linalg.lstsq(B/etc[:, None], tc/etc, rcond=None); oc2 = tc - B @ cb
for k in range(len(n)): P_(f'  n {int(n[k]):+d} BTJD {tc[k]:.4f}: O-C {1440*oc[k]:+6.1f} min (after sinusoid {1440*oc2[k]:+5.1f})')
amp = np.hypot(cb[2], cb[3])
P_(f'  line: P {cf[1]:.6f} d, rms {1440*np.std(oc):.1f} min, chi2 {np.sum((oc/etc)**2):.0f} for {len(n) - 2} dof; '
   f'with the 58.99-d sinusoid: P {cb[1]:.6f} d, semi-amplitude {1440*amp:.1f} min, rms {1440*np.std(oc2):.1f} min, chi2 {np.sum((oc2/etc)**2):.0f} for {len(n) - 4} dof')
# periods 20-120 d scanned
best = []
for Pt in np.arange(15, 150, 0.25):
    ph = 2*np.pi*tc/Pt; B = np.vstack([np.ones(len(n)), n, np.cos(ph), np.sin(ph)]).T
    c_, *_ = np.linalg.lstsq(B/etc[:, None], tc/etc, rcond=None); best.append((np.sum(((tc - B @ c_)/etc)**2), Pt))
best.sort(); P_(f'  sinusoid period scan 15-150 d: best chi2 {best[0][0]:.0f} at {best[0][1]:.2f} d; at 58.99 d see above')
open('reviews/duet-findings/triples/r776-switch-output.txt', 'w').write('\n'.join(OUT) + '\n')

# Order-of-magnitude geometry: the Gaia single-lined star taken as the tertiary (the eclipses are 14-16 ppt and grazing, so the
# eclipsing pair is faint against it); its mass function gives the pair's mass for a tertiary of 1-2.5 Msun (outer orbit at
# DR4's 86 deg); the nodal period P_nod ~ (4/3)(m123/m3)(P_out^2/P_in)(1-e_out^2)^1.5 / cos(i_mut) (Soderhjelm 1975, inner
# orbit circular); the eclipse band |90 - i_in| < (R1 + R2)/a_in with main-sequence radii R = m^0.8 for an equal-mass pair;
# the band is crossed at up to i_mut * 2 pi / P_nod; the dynamical timing amplitude ~ (1/2pi)(m3/m123)(P_in^2/P_out)(1-e_out^2)^-1.5.
P_()
P_('Geometry (Gaia star = tertiary; pair equal-mass main sequence):')
from scipy.optimize import brentq
K, Po_, eo, Pi = 38.52, 58.99, 0.282, P
fM = 1.0361e-7*K**3*Po_*(1 - eo**2)**1.5
P_(f'  mass function {fM:.3f} Msun')
for m3 in (1.0, 1.5, 2.0, 2.5):
    m12 = brentq(lambda m: m**3*np.sin(np.radians(86))**3/(m + m3)**2 - fM, 0.05, 20)
    a = (m12*(Pi/365.25)**2)**(1/3)*215.03; R = 2*(m12/2)**0.8; band = np.degrees(R/a)
    for im in (10, 20, 40):
        Pn = (4/3)*((m12 + m3)/m3)*(Po_**2/Pi)*(1 - eo**2)**1.5/np.cos(np.radians(im))/365.25
        rate = im*2*np.pi/Pn
        P_(f'  m3 {m3:.1f}: pair {m12:.2f} Msun, a_in {a:.1f} Rsun, band +-{band:.1f} deg; i_mut {im:2d}: nodal period {Pn:.1f} yr, '
           f'crossing rate up to {rate:.1f} deg/yr, band crossed in >= {2*band/rate:.1f} yr')
    Adyn = (1/(2*np.pi))*(m3/(m12 + m3))*(Pi**2/Po_)*(1 - eo**2)**-1.5*1440
    P_(f'           dynamical timing semi-amplitude ~ {Adyn:.0f} min')
open('reviews/duet-findings/triples/r776-switch-output.txt', 'w').write('\n'.join(OUT) + '\n')
