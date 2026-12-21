"""R2347 (TIC 234527336): the pair's inclination history read straight from the eclipses, TESS and ASAS-SN together, with
no third-body model.
  - TESS: |cos i| from the physical model (2020.6, 2023.6, 2025.6; r2347_model.py), the grazing 2018 eclipses (sectors 1 and
    2; r2347_2018.py) and sector 104's cube T14 (2026.4), as r2347_nbody.py uses them.
  - ASAS-SN g: Earthshine's per-half-year depths (r2347-asassn-halfyears.csv: scale times the 234.5-d solution's model
    depth), each turned into |cos i| through r2347_model.py's primary depth with the g-band third light that r2347_asassn.py
    fits (J held at the TESS value; J and third light are degenerate in depth alone), at that half-year's effective date
    from r2347_asassn.py. Half-years whose depth sits on the flat bottom of the total eclipse (within 2.5 sigma of it) give only
    a bound and are left out; so are the two with depth errors above 25%.
Signed cos i (positive before the 2023 edge-on passage) is fitted with a straight line and with a quadratic in time, and
each is run forward to the end of eclipses (|cos i| 0.0901).
The three-body joint fits of r2347_asassn.py (r2347-nbody-asassn.json, and with a 3-min floor on the TESS times
r2347-nbody-asassn-floor.json) are listed at the same dates for comparison.
Run from the repository root:  python3 reviews/duet-findings/triples/r2347_tilt.py > reviews/duet-findings/triples/r2347-tilt-output.txt"""
import os, sys, json
import numpy as np, pandas as pd
from scipy.optimize import brentq
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.argv = sys.argv[:1]
import r2347_asassn as A

fit = json.load(open(os.path.join(HERE, 'r2347-nbody-asassn.json')))[0]
J, L3g = A.BEST['J'], None
# g-band third light with J at the TESS value, at the best joint solution
from scipy.optimize import least_squares
r = least_squares(lambda z: A.extra(fit['x'], [J, z[0], z[1]])[2], [0.05, 0.0], bounds=([0, -60], [0.6, 60]))
L3g = r.x[0]
print(f'g-band third light with J {J:.3f}: {L3g:.3f}')


def ci_of_depth(d):
    f = lambda c: A.depth(c, J, L3g) - d
    if f(0.0) < 0 or f(0.0901) > 0: return np.nan
    return brentq(f, 0.0, 0.0901)


Dflat = A.depth(0.0, J, L3g)
rows = []
for k, (y, te) in enumerate(zip(A.H.half_year, A.TEFF)):
    d, de = A.OBS_D[k], A.OBS_DE[k]
    yr = 2014.936 + te/365.25
    if de/d > 0.25: print(f'  ASAS-SN {y:.1f}: depth {d:.0f} +- {de:.0f} ppt, left out (error > 25%)'); continue
    if d > Dflat - 2.5*de:
        print(f'  ASAS-SN {y:.1f}: depth {d:.0f} +- {de:.0f} ppt against the flat bottom {Dflat:.0f}: |cos i| below about 0.012'); continue
    c = ci_of_depth(d); lo = ci_of_depth(min(d + de, Dflat - 0.1)); hi = ci_of_depth(max(d - de, 0.5))
    rows.append(('ASAS-SN', yr, c, (hi - lo)/2))
    print(f'  ASAS-SN {y:.1f} ({yr:.2f}): depth {d:.0f} +- {de:.0f} ppt -> |cos i| {c:.4f} +- {(hi - lo)/2:.4f}')
tess = [(2018.60, 0.0893, 0.0008), (2018.67, 0.0882, 0.0005), (2020.64, 0.0458, 0.001), (2023.64, 0.0089, 0.001), (2025.62, 0.0513, 0.001), (2026.38, 0.067, 0.003)]
for t in tess: rows.append(('TESS', *t))
rows.sort(key=lambda r: r[1])
print('\n  source    date     |cos i|')
for s, t, c, e in rows: print(f'  {s:8s} {t:.2f}   {c:.4f} +- {e:.4f}')

T = np.array([r[1] for r in rows]); Cabs = np.array([r[2] for r in rows]); E = np.array([r[3] for r in rows])
for sign23 in (+1, -1):
    S = np.where(T < 2023.0, Cabs, -Cabs)
    if sign23 == -1: S = np.where(np.isclose(T, 2023.64), -0.0089, S)
    else: S = np.where(np.isclose(T, 2023.64), +0.0089, S)
    print(f'\n2023.6 taken as cos i {sign23*0.0089:+.4f} (the eclipses cannot tell the sign):')
    t0 = 2023.0
    for deg in (1, 2):
        w = 1/E**2
        c, cov = np.polyfit(T - t0, S, deg, w=1/E, cov='unscaled')
        res = (S - np.polyval(c, T - t0))/E; chi2 = float(np.sum(res**2))
        sc = max(1.0, chi2/(len(T) - deg - 1)); cov = cov*sc
        g = lambda tt: np.polyval(c, tt - t0) + 0.0901
        tend = brentq(g, 2026.4, 2035.0) if g(2026.4)*g(2035.0) < 0 else np.nan
        # error of the end date by drawing from the scaled covariance
        rng = np.random.default_rng(1); ends = []
        for cc in rng.multivariate_normal(c, cov, 2000):
            gg = lambda tt: np.polyval(cc, tt - t0) + 0.0901
            if gg(2026.4)*gg(2040.0) < 0: ends.append(brentq(gg, 2026.4, 2040.0))
        q = np.percentile(ends, [16, 50, 84]) if ends else [np.nan]*3
        rate = [np.polyval(np.polyder(c), y - t0) for y in (2020.6, 2023.6, 2026.4)]
        print(f'  degree {deg}: chi2 {chi2:.1f} for {len(T) - deg - 1}; d(cos i)/dt at 2020.6/2023.6/2026.4 ' + ' '.join(f'{v:+.4f}' for v in rate) +
              f' per yr; eclipses end {tend:.2f} ({q[0]:.2f}-{q[2]:.2f})' + ('; residuals ' + ' '.join(f'{v:+.1f}' for v in res)))
        print('     forecast |cos i| (TESS-band primary depth) 2026.9/2027.2/2027.5/2027.8/2028.1: ' +
              ' '.join(f'{-np.polyval(c, y - t0):.3f} ({A.depth(min(0.0901, -np.polyval(c, y - t0))):.0f})' for y in (2026.9, 2027.2, 2027.5, 2027.8, 2028.1)))
        if deg == 2:
            print(f'     quadratic term {c[0]:+.5f} +- {np.sqrt(cov[0, 0]):.5f} per yr^2 ({c[0]/np.sqrt(cov[0, 0]):+.1f} sigma)')

ts = A.LINE_T0 + np.round((np.array([A.yr2btjd(y) for y in (2026.9, 2027.2, 2027.5, 2027.8, 2028.1)]) - A.LINE_T0)/A.LINE_P)*A.LINE_P
mt, mc = A.at(fit['x'], ts, ['P']*len(ts))
print('\nThree-body joint fit (r2347-nbody-asassn.json) at the same dates: ' + ' '.join(f'{abs(v):.3f} ({A.depth(abs(v)):.0f})' for v in mc))
ff = json.load(open(os.path.join(HERE, 'r2347-nbody-asassn-floor.json')))[0]
mt, mc = A.at(ff['x'], ts, ['P']*len(ts))
print('The same with a 3-min floor on the TESS times (r2347-nbody-asassn-floor.json):   ' + ' '.join(f'{abs(v):.3f} ({A.depth(abs(v)):.0f})' for v in mc))

# check, not in the fits: sector 104's cube primaries against sectors 95-96's (r2347-band.csv) read through the same depth curve
bd = pd.read_csv(os.path.join(HERE, 'r2347-band.csv'))
p = bd[bd.kind == 'P']; r104 = p[p.sector == 104].depth_ppt.mean()/p[p.sector.isin([95, 96])].depth_ppt.mean()
d95 = A.depth(0.0513)
cs = [brentq(lambda c: A.depth(c) - r104*f*d95, 0.0, 0.0901) for f in (1.05, 1.0, 0.95)]
cl = np.polyfit(T - 2023.0, np.where(T < 2023.0, Cabs, -Cabs), 1, w=1/E)
c4 = abs(A.at(ff['x'], [A.LINE_T0 + round((A.yr2btjd(2026.41) - A.LINE_T0)/A.LINE_P)*A.LINE_P], ['P'])[1][0])
c3 = abs(A.at(fit['x'], [A.LINE_T0 + round((A.yr2btjd(2026.41) - A.LINE_T0)/A.LINE_P)*A.LINE_P], ['P'])[1][0])
print(f'\nSector 104 cube primaries / sectors 95-96 cube primaries: {r104:.3f}; with 2025.6 at |cos i| 0.0513 that puts 2026.41 at {cs[1]:.4f} '
      f'({cs[0]:.4f}-{cs[2]:.4f} for +-5% in the ratio); the straight line gives {-np.polyval(cl, 2026.41 - 2023.0):.4f}, the three-body joint fit {c3:.4f}, with the 3-min floor {c4:.4f}')
