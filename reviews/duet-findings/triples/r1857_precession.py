r"""R1857 (TIC 95816910): its eclipses came and went because the inner pair's orbit is tilting
through the eclipse band on Gaia DR4's 259-d tertiary orbit.

1. Fits the seven QLP primary eclipses of sectors 22, 45 and 46 (SAP flux, quadratic baseline over
   +-0.6 d, quadratic limb darkening 0.33/0.22) with one radius ratio k, one a/R1 and one third-light
   fraction l3 shared by all, and one impact parameter per epoch (2020, 2021). It refits with l3 held
   at 0-0.8 to show how b depends on it.
2. Puts |b(t)| = (a/R1) |cos i_out cos j + sin i_out sin j cos(phi0 + 2 pi t / T_node)| through the
   2020 and 2021 values and sector 72's empty windows (|b| >= 1.45, below which the model eclipse is
   1 ppt or deeper), over a grid of mutual inclination j, node phase phi0, tertiary mass m3 and
   DR4's i_out +- 2 sigma, with the quadrupole nodal period
   T_node = 4/3 (m123/m3) P_out^2/P_in (1 - e_out^2)^1.5 / |cos j| (inner angular momentum neglected).
3. Reads off, for every solution, when the eclipses switched on, when they switched off and when they
   next return.

Inputs: switch-events-R1857.csv (event times), Gaia DR4's Orbital row for Gaia DR3 3986646918263930240
(reviews/2026-12-08-errata-run98-asks/dr4-orbits.csv), QLP light curves from MAST's public bucket.
Inner masses m1 1.15, m2 0.72 Msun follow from the fitted density, k and the third light (see output).
Network; numpy, pandas, scipy, astropy, batman. Run from the repository root.

    python reviews/duet-findings/triples/r1857_precession.py
"""
import os, io, urllib.request
import numpy as np, pandas as pd, batman
from astropy.io import fits
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
P = 9.50990739
QLP = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{s:04d}/0000/0000/9581/6910/hlsp_qlp_tess_ffi_s{s:04d}-0000000095816910_tess_v01_llc.fits'
ev = pd.read_csv(os.path.join(HERE, 'switch-events-R1857.csv'))
lc = {s: fits.open(io.BytesIO(urllib.request.urlopen(QLP.format(s=s)).read()))[1].data for s in (22, 45, 46, 72)}

segs = []
for _, r in ev.iterrows():
    d = lc[int(r.sector)]
    m = (d['QUALITY'] == 0) & np.isfinite(d['SAP_FLUX'])
    t, f = d['TIME'][m], d['SAP_FLUX'][m]
    w = np.abs(t - r.tc) < 0.6; t, f = t[w], f[w]
    oot = np.abs(t - r.tc) > 0.16
    f = f / np.polyval(np.polyfit(t[oot] - r.tc, f[oot], 2), t - r.tc)
    segs.append(dict(s=int(r.sector), tc=r.tc, t=t, f=f, sig=np.std(f[oot]),
                     exp=0.02083 if r.sector == 22 else 0.006945, grp=0 if r.sector == 22 else 1))


def model(k, ar, b, l3, dt, seg):
    pm = batman.TransitParams(); pm.t0 = seg['tc'] + dt; pm.per = P; pm.rp = k; pm.a = ar
    pm.inc = np.degrees(np.arccos(np.clip(b / ar, -1, 1))); pm.ecc = 0; pm.w = 90
    pm.u = [0.33, 0.22]; pm.limb_dark = 'quadratic'
    return (batman.TransitModel(pm, seg['t'], supersample_factor=7, exp_time=seg['exp']).light_curve(pm) - 1) * (1 - l3) + 1


def fit(l3fix=None):
    n = len(segs)
    def res(p):
        k, ar, b0, b1 = p[:4]; l3 = p[4] if l3fix is None else l3fix; dts = p[-n:]
        return np.concatenate([(model(k, ar, (b0, b1)[s['grp']], l3, dts[i], s) - s['f']) / s['sig'] for i, s in enumerate(segs)])
    best = None
    for k0 in (0.2, 0.4, 0.6, 0.9):
        for l30 in ((0.0, 0.3, 0.6) if l3fix is None else (None,)):
            p0 = [k0, 18, 0.8, 0.3] + ([l30] if l3fix is None else []) + [0] * n
            lo = [0.05, 3, 0, 0] + ([0] if l3fix is None else []) + [-0.01] * n
            hi = [1.5, 60, 2, 2] + ([0.95] if l3fix is None else []) + [0.01] * n
            r = least_squares(res, p0, bounds=(lo, hi))
            if best is None or r.cost < best.cost: best = r
    return best

b = fit()
cov = np.linalg.pinv(b.jac.T @ b.jac) * (2 * b.cost / (len(b.fun) - len(b.x)))
err = np.sqrt(np.diag(cov))
k, aR, b20, b21, l3 = b.x[:5]
print('1. QLP primary eclipses, sectors 22 (2 events), 45-46 (5 events); out-of-eclipse rms ' +
      ', '.join('%.2f' % (1e3 * s['sig']) for s in segs) + ' ppt')
for nme, v, e in zip(('k = R2/R1', 'a/R1', '|b| 2020 (s22)', '|b| 2021 (s45-46)', 'third light l3'), b.x, err):
    print('   %-18s %.3f +- %.3f' % (nme, v, e))
print('   chi2 %.0f for %d points' % (2 * b.cost, len(b.fun)))
print('   with l3 held:')
for l3f in (0.0, 0.3, 0.5, 0.6, 0.7, 0.8):
    r = fit(l3f)
    print('     l3 %.1f: k %.3f a/R1 %.2f |b| 2020 %.3f 2021 %.3f chi2 %.0f' % (l3f, *r.x[:4], 2 * r.cost))
rho = 3 * np.pi * aR**3 / (6.674e-11 * (P * 86400)**2) / 1410.
print('   rho1 (1 + q) = %.2f rho_sun; with m1 1.15, m2 0.72 Msun: R1 %.2f, R2 %.2f Rsun' %
      (rho, (1.15 / (rho / (1 + 0.72 / 1.15)))**(1 / 3), k * (1.15 / (rho / (1 + 0.72 / 1.15)))**(1 / 3)))
for bb in (1.3, 1.4, 1.45, 1.5):
    seg = dict(tc=0.0, t=np.array([0.0]), exp=0.0007)
    print('   model depth at |b| = %.2f: %.1f ppt' % (bb, 1e3 * (1 - model(k, aR, bb, l3, 0, seg)[0])))
s72 = lc[72]['TIME']
print('   sector 72 spans BTJD %.1f-%.1f; its covered windows hold 0.3 +- 0.2 ppt (switch_search.py)' % (s72[0], s72[-1]))

# 2. precession grid
o = pd.read_csv(os.path.join(HERE, '..', '..', '2026-12-08-errata-run98-asks', 'dr4-orbits.csv'))
orb = o[(o.row_id == 'R1857') & (o.nss_solution_type == 'Orbital')].iloc[0]
P_out, e_out, i_out, i_err = orb.period, orb.eccentricity, orb.inclination, orb.inclination_error
m12 = 1.87
print('\n2. Gaia DR4 outer orbit (Orbital, significance %.1f): P %.2f d, e %.3f, i %.2f +- %.2f deg; '
      'SB1 row %.2f d' % (orb.significance, P_out, e_out, i_out, i_err,
                          o[(o.row_id == 'R1857') & (o.nss_solution_type == 'SB1')].period.iloc[0]))
T20, T21, T72 = 1913.0, 2550.0, 3273.0
obs = {T20: (b20, 0.03), T21: (b21, 0.12)}  # half-widths cover l3 0.6-0.7 and the fit errors
yr = 365.25
sol = []
ph = np.radians(np.arange(0, 360, 0.25))
for m3 in (0.8, 1.0, 1.3, 1.6):
    for io in i_out + i_err * np.array([-2, -1, 0, 1, 2]):
        A = np.radians(io)
        for jd in np.arange(0.25, 180, 0.25):
            J = np.radians(jd)
            if abs(np.cos(J)) < 1e-6: continue
            T = 4 / 3 * (m12 + m3) / m3 * P_out**2 / P * (1 - e_out**2)**1.5 / abs(np.cos(J))
            bt = lambda t: aR * np.abs(np.cos(A) * np.cos(J) + np.sin(A) * np.sin(J) * np.cos(ph + 2 * np.pi * (t - T20) / T))
            ok = bt(T72) >= 1.45
            for t, (c, h) in obs.items(): ok &= np.abs(bt(t) - c) <= h
            sol += [(m3, io, jd, T, p) for p in ph[ok]]
S = pd.DataFrame(sol, columns=['m3', 'i_out', 'j', 'T', 'phi0'])
print('   %d solutions over m3 0.8-1.6, i_out +-2 sigma, j, phi0' % len(S))
print('   m3   smallest j (prograde)   largest j (retrograde)   T_node (yr)')
for m3, g in S.groupby('m3'):
    print('   %.1f   %5.2f                   %6.2f                   %.0f-%.0f' % (m3, g.j.min(), g.j.max(), g['T'].min() / yr, g['T'].max() / yr))


def year(btjd):
    return 2014.0 + (btjd + 341.5) / yr  # BTJD 0 = JD 2457000.0; JD 2456658.5 = 2014.0


tt = np.arange(T20 - 60 * yr, T20 + 250 * yr, 5.0)
on_, off_, back_, cross = [], [], [], []
for s in S.itertuples():
    A, J = np.radians(s.i_out), np.radians(s.j)
    bs = aR * (np.cos(A) * np.cos(J) + np.sin(A) * np.sin(J) * np.cos(s.phi0 + 2 * np.pi * (tt - T20) / s.T))
    w = (tt >= T20) & (tt <= T21); cross.append(bs[w].max() * bs[w].min() < 0)
    on = np.abs(bs) < 1.45
    i = np.searchsorted(tt, T20)
    while i > 0 and on[i - 1]: i -= 1
    on_.append(year(tt[i]))
    i = np.searchsorted(tt, T21)
    while i < len(tt) and on[i]: i += 1
    off_.append(year(tt[i]))
    while i < len(tt) and not on[i]: i += 1
    back_.append(year(tt[i]) if i < len(tt) else np.nan)
q = lambda x: '%.1f (5-95%%: %.1f-%.1f)' % tuple(np.nanpercentile(x, [50, 5, 95]))
print('\n3. solutions whose b changes sign between 2020 and 2021: %d of %d' % (sum(cross), len(cross)))
print('   eclipses switched on (|b| fell below 1.45): %s' % q(on_))
print('   eclipses switched off:                      %s' % q(off_))
print('   eclipses next return:                       %s; earliest %.0f' % (q(back_), np.nanmin(back_)))
