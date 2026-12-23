"""R543 (TIC 370553309, 11.54 d, 22-ppt 9.8-h primaries): are its eclipse times' departures from a line (the light curves'
sector means of timing/epoch_accel_timing.py, which gaia-geometry/pm_walk_accel_orbits.py could fit only with a 1.6-1.8-yr
orbit pulling harder than Gaia DR4 sees) the star's, or the light-curve template's?
Input: timing/r543-cube-vs-lc.csv (timing/cube_vs_lc_sectors.py R543 10,11,36,37,38,63,64,65,90): every sector timed on the
light curves (template, ruwe_all_sectors) and on the full-frame cube (each eclipse with its own trapezoid). Fits a line and
a parabola to each set, primaries and secondaries apart, with a 0.5-min floor, and sets the parabola's quadratic term against
the line-of-sight curvature Gaia DR4's sky acceleration would give if it pointed along the line of sight
(tau'' = 8.317 a/plx min/yr^2; gaia-geometry/epoch-acceleration-82.csv).
Run from the repository root:  python3 reviews/duet-findings/timing/r543_cube.py > reviews/duet-findings/timing/r543-cube-output.txt"""
import os
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
D = pd.read_csv(os.path.join(HERE, 'r543-cube-vs-lc.csv'))
A = pd.read_csv(os.path.join(HERE, '..', 'gaia-geometry', 'epoch-acceleration-82.csv')).set_index('row_id').loc['R543']
TAU = 8.317*A.acc_mod/A.parallax
print(f'R543: Gaia DR4 sky acceleration {A.acc_mod:.3f} mas/yr^2 ({A.acc_sigma:.1f} sigma) at parallax {A.parallax:.3f} mas: '
      f'{TAU:.2f} min/yr^2 of eclipse-time curvature if all along the line of sight')
for kind in ('pri', 'sec'):
    g = D[D.kind == kind].sort_values('btjd')
    for lab, ycol, ecol, tcol in (('light curves (template)', 'lc_oc', 'lc_err', 'lc_btjd'), ('cube (trapezoid)', 'cube_oc', 'cube_err', 'btjd')):
        h = g[g[ycol].notna()]
        t = h[tcol].values; y = h[ycol].values; s = np.hypot(h[ecol].values, 0.5); x = (t - t.mean())/365.25
        out = []
        for X in (np.column_stack([np.ones_like(x), x]), np.column_stack([np.ones_like(x), x, x*x])):
            Aw = X/s[:, None]; c, *_ = np.linalg.lstsq(Aw, y/s, rcond=None); r = (y - X @ c)/s
            cov = np.linalg.pinv(Aw.T @ Aw); out.append((float(r @ r), c, np.sqrt(np.diag(cov))))
        (cl, _, _), (cq, cqc, cqe) = out
        print(f'  {kind}, {lab}: {len(t)} sectors, O-C {np.ptp(y):.1f} min range; line chi2 {cl:.1f} for {len(t) - 2}, '
              f'parabola {cq:.1f} for {len(t) - 3} (quadratic {cqc[2]:+.2f} +- {cqe[2]:.2f} min/yr^2); sector means '
              + ' '.join(f'{v:+.1f}' for v in y))
