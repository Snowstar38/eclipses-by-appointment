"""TIC 143047115: predicted conjunction-B eclipses 2026-12 to 2031 (mid-time, depth, duration).
Mid-times: the line through the six TESS eclipses (geometry.json), error = line error; the third-body runs kept by
nbody.py add a possible timing swing (their 5-95% range at 2027-01-03 is in nbody-grid.csv, typically +-20 min, up to
+-60 min for massive, eccentric, close third bodies). UTC here is the barycentric instant on the UTC scale; the
geocentric arrival is given too (astropy built-in ephemeris).
Depth and T14: (a) straight line in delta through the three sectors (weighted), with r1 0.1646, r2 0.025, L2 from
geometry.json; error from the line; (b) 5, 50, 95% of the third-body runs of nbody.py with chi2 (without the Gaia-period term) < 10, at the cycles it computes.
Run from the repository root: python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic143047115/predictions.py
Writes predictions.csv."""
import os, sys, json, csv
import numpy as np
from astropy.time import Time
from astropy.coordinates import SkyCoord, EarthLocation
import astropy.units as u
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from geometry import overlap, vsky
G = json.load(open(os.path.join(HERE, 'geometry.json'))); E = G['ephemeris']; b = [r for r in G['fits_by_r2'] if r['r2'] == 0.025][0]; r1, r2, L2 = G['r1_adopted'], 0.025, b['L2']
yr = np.array([2021.21, 2023.23, 2026.11]); d = np.array([b[f'delta_{s}'] for s in (36, 63, 100)]); de = np.maximum([b[f'delta_{s}_err'] for s in (36, 63, 100)], 0.0015)
A = np.array([np.ones(3), yr - 2024]).T; cov = np.linalg.inv((A / de[:, None]).T @ (A / de[:, None])); co = cov @ (A / de[:, None]).T @ (d / de)
print('delta line: %.5f +- %.5f at 2024.0, rate %.5f +- %.5f per yr; chi2 %.2f (1 dof)' % (co[0], np.sqrt(cov[0, 0]), co[1], np.sqrt(cov[1, 1]), np.sum(((d - A @ co) / de) ** 2)))
kept = list(csv.DictReader(open(os.path.join(HERE, 'nbody-kept.csv')))) if os.path.exists(os.path.join(HERE, 'nbody-kept.csv')) else []
kept = [r for r in kept if float(r['chi2']) - float(r['chi_gaiaP']) < 10.0]          # the closer half: within about 5 of the best run
NF = {153: 100, 154: 101, 180: 127, 206: 153, 233: 180, 259: 206}             # nbody cycle label -> cycle of the line
star = SkyCoord(167.665201522605 * u.deg, -9.27818155481967 * u.deg); geo = EarthLocation.from_geocentric(0 * u.m, 0 * u.m, 0 * u.m)
rows = []
for n in sorted(set(list(range(99, 110)) + list(range(110, 240, 13)) + list(NF.values()))):
    tb = E['T0'] + n * E['P']; et = np.hypot(E['T0_err'], n * E['P_err']) * 1440
    T = Time(tb + 2457000, format='jd', scale='tdb'); tg = T
    for _ in range(2): tg = T - Time(tg.jd, format='jd', scale='tdb', location=geo).light_travel_time(star, ephemeris='builtin')
    y = 2000 + (tb + 2457000 - 2451545) / 365.25; dl = co[0] + co[1] * (y - 2024); dle = np.sqrt(cov[0, 0] + cov[1, 1] * (y - 2024) ** 2 + 2 * cov[0, 1] * (y - 2024))
    dep = [L2 * overlap(np.array([x]), r1, r2)[0] * 1e3 for x in (dl - dle, dl, dl + dle)]; T14 = [2 * np.sqrt(max((r1 + r2) ** 2 - x * x, 0)) / vsky() * 24 for x in (dl - dle, dl, dl + dle)]
    row = dict(cycle=n, btjd_tdb=round(tb, 4), err_min=round(et, 0), utc_barycentric=T.utc.iso[:16], utc_geocentric=tg.utc.iso[:16], year=round(y, 2),
               depth_line_ppt=round(dep[1], 2), depth_line_lo=round(dep[2], 2), depth_line_hi=round(dep[0], 2), T14_line_h=round(T14[1], 1), T14_lo=round(T14[2], 1), T14_hi=round(T14[0], 1))
    k = [key for key, v in NF.items() if v == n]
    if k and kept:
        q = np.array([float(r[f'depth_n{k[0]}']) for r in kept]); row.update(depth_runs_p05=round(float(np.percentile(q, 5)), 2), depth_runs_med=round(float(np.median(q)), 2), depth_runs_p95=round(float(np.percentile(q, 95)), 2),
                                                                          runs_with_no_eclipse_pct=round(float(np.mean(q < 0.3) * 100)))
    rows.append(row)
keys = list(rows[0]) + ['depth_runs_p05', 'depth_runs_med', 'depth_runs_p95', 'runs_with_no_eclipse_pct']
with open(os.path.join(HERE, 'predictions.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
for r in rows[:4] + rows[11::3]: print(r)
end = 2024 + (r1 + r2 - co[0]) / co[1]; print('line reaches r1 + r2 (last contact) at %.1f; range %.1f-%.1f for the rate error' % (end, 2024 + (r1 + r2 - co[0]) / (co[1] + np.sqrt(cov[1, 1])), 2024 + (r1 + r2 - co[0]) / (co[1] - np.sqrt(cov[1, 1]))))
