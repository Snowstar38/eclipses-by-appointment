"""R012 (TIC 339787086, 3.779 d): eclipse times in TESS sectors 14, 40, 54 and 81 and the drift inside each sector.
Times from timing/ruwe_all_sectors.py's machinery (as in the sweeps); within each sector a line in time (one offset for
the secondaries) gives the O - C drift, and v = c x drift is the pair's line-of-sight velocity against the mean
ephemeris. Needs numpy, pandas, astropy. Network. Run from the repository root:
  python3 reviews/duet-findings/timing/r012_insector.py > reviews/duet-findings/timing/r012-insector-output.txt
Writes timing/r012-events.csv."""
import os, sys, io, contextlib
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruwe_all_sectors as R, etv_sweep_untimed as U

C = 299792.458
ks = U.keys_in(339787086, [14, 40, 54, 81]); R.keys = lambda _t, _k=ks: _k
with contextlib.redirect_stdout(io.StringIO()):
    ev, eph = R.run('R012', 339787086, 3.77941348)
ev = ev[ev.best]; ev.to_csv('reviews/duet-findings/timing/r012-events.csv', index=False, float_format='%.7g')
print(f"R012: P {eph['P']:.6f} d; {len(ev)} eclipse times")
for sct, d in ev.groupby('sector'):
    u = (d.btjd - d.btjd.mean()) / 100; sec = (d.kind == 'sec') * 1.0
    A = np.column_stack([np.ones(len(d)), u, sec]); W = 1 / d.err_min.values
    c, *_ = np.linalg.lstsq(A * W[:, None], d.oc_min.values * W, rcond=None)
    cv = np.linalg.inv((A * W[:, None]).T @ (A * W[:, None])); r = (d.oc_min.values - A @ c) * W
    k = max(1.0, float(r @ r) / max(len(d) - 3, 1)) ** 0.5
    print(f'  sector {sct}: {len(d)} eclipses, mean O-C {np.average(d.oc_min, weights=W ** 2):+.2f} min; drift {c[1]:+.1f} +- {np.sqrt(cv[1, 1]) * k:.1f} min per 100 d '
          f'(errors x {k:.2f}), v = {c[1] * 60 / 8.64e6 * C:+.1f} +- {np.sqrt(cv[1, 1]) * k * 60 / 8.64e6 * C:.1f} km/s')

# Circular light travel fitted to every time (errors with a 0.3-min floor; offset, period, secondary offset and the
# sinusoid free), lowest local minima over 20-3000 d, with the mass function each needs.
t = ev.btjd.values; y = ev.oc_min.values; s = np.hypot(ev.err_min.values, 0.3); sec = (ev.kind == 'sec').values * 1.0
B = np.column_stack([np.ones_like(t), (t - 2600) / 1000, sec])
c, *_ = np.linalg.lstsq(B / s[:, None], y / s, rcond=None)
print(f'\ncircular light travel: a line gives chi2 {np.sum(((y - B @ c) / s) ** 2):.0f} for {len(t) - 3}')
P = np.exp(np.linspace(np.log(20), np.log(3000), 20000)); res = []
for p in P:
    n = 2 * np.pi / p; A = np.column_stack([B, np.cos(n * t), np.sin(n * t)]); c, *_ = np.linalg.lstsq(A / s[:, None], y / s, rcond=None)
    res.append((np.sum(((y - A @ c) / s) ** 2), np.hypot(c[3], c[4])))
res = np.array(res)
for i in sorted([i for i in range(1, len(P) - 1) if res[i, 0] < res[i - 1, 0] and res[i, 0] < res[i + 1, 0]], key=lambda i: res[i, 0])[:6]:
    a = res[i, 1] / (499.005 / 60)
    print(f'  P3 {P[i]:7.1f} d: chi2 {res[i, 0]:6.1f} for {len(t) - 6}, semi-amplitude {res[i, 1]:5.2f} min, mass function {a ** 3 / (P[i] / 365.25) ** 2:.2f} Msun')
