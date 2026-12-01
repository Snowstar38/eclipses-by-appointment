"""R729 (TIC 236223193): where sector 82's one eclipse can be.
Sector 82 (August 2024) holds one eclipse of the shallower family ('other'); the deep one falls after the sector
ends. QLP (and the FFI cube for camera 2, CCD 1) has no cadences between BTJD 3552.164 and 3552.377, a 5.1-h gap,
and the eclipse lasts 5.1 h. This places a trapezoid of the family's own shape (r729-events.csv: duration, ingress,
depth, varied over their sector-to-sector range) on QLP's DET_FLUX with a local linear baseline, scans its centre,
and keeps every centre within delta chi2 < 9 of the best for any shape: the robust range of the eclipse time.
That range is set against the common linear ephemeris of both families (same as r729_times.py).
Run from the repository root after r729_times.py:  python3 reviews/duet-findings/gaia-errors/r729_s82.py
"""
import os, sys, csv, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r729_times as R
from astropy.io import fits

rows = list(csv.DictReader(open(os.path.join(R.HERE, 'r729-events.csv'))))
oth = [r for r in rows if r['family'] == 'other']
Ds = np.array([float(r['duration_d']) for r in oth]); gs = np.array([float(r['ingress_d']) for r in oth])
deps = np.array([float(r['depth_ppt']) for r in oth]) / 1e3
R.load(R.KEYS[4])
d = fits.open(os.path.join(R.CACHE, os.path.basename(R.KEYS[4])))[1].data
t, y = d['TIME'], d['DET_FLUX']; ok = np.isfinite(t) & np.isfinite(y)
w = ok & (np.abs(t - 3552.27) < 0.7); t, y = t[w], y[w]
rms = np.std(y[np.abs(t - 3552.27) > 0.25])
gap = np.diff(t).argmax(); print(f'gap in sector 82: BTJD {t[gap]:.4f} to {t[gap+1]:.4f} ({(t[gap+1]-t[gap])*24:.2f} h); '
                                   f'the family lasts {Ds.mean()*24:.2f} h (range {Ds.min()*24:.2f}-{Ds.max()*24:.2f}), ingress {gs.mean()*24:.2f} h, depth {deps.mean()*1e3:.1f} ppt')


def trap(tc, D, g):
    x = np.abs(t - tc); return np.where(x <= D / 2 - g, 1.0, np.where(x >= D / 2, 0.0, (D / 2 - x) / g))


grid = np.arange(3552.10, 3552.45, 0.0005); allowed = np.zeros(len(grid), bool); bests = []
for D in np.linspace(Ds.min(), Ds.max(), 5):
    for g in np.linspace(gs.min(), gs.max(), 5):
        for dep in (deps.min(), deps.max()):
            chi = []
            for tc in grid:
                mod = 1 - dep * trap(tc, D, g); X = np.vstack([np.ones_like(t), t - 3552.27]).T * mod[:, None]
                c = np.linalg.lstsq(X, y, rcond=None)[0]; chi.append(np.sum((y - X @ c)**2) / rms**2)
            chi = np.array(chi); allowed |= chi < chi.min() + 9; bests.append(grid[chi.argmin()])
lo, hi = grid[allowed].min(), grid[allowed].max()
print(f'eclipse centre: best {np.min(bests):.4f}-{np.max(bests):.4f} across shapes; delta chi2 < 9 for any shape: {lo:.4f}-{hi:.4f}')
# common ephemeris of both families (r729_times.py's joint fit)
tt = np.array([float(r['btjd']) for r in rows]); e = np.array([float(r['err_d']) for r in rows]); o = np.array([r['family'] == 'other' for r in rows], float)
n = np.round((tt - R.TA - o * R.SEP * R.P0) / R.P0)
A = np.vstack([np.ones_like(n), n, o]).T; W = 1 / e**2; c = np.linalg.solve(A.T @ (A * W[:, None]), A.T @ (W * tt))
res = (tt - A @ c) * 1440
n82 = np.round((3552.27 - c[0] - c[2]) / c[1]); pred = c[0] + c[2] + n82 * c[1]
print(f'common ephemeris: P {c[1]:.6f} d; other-family O-C by sector (min): ' +
      ', '.join(f's{r["sector"]} {x:+.1f}' for r, x in zip(rows, res) if r['family'] == 'other') +
      f'; sector 82: {(lo-pred)*1440:+.0f} to {(hi-pred)*1440:+.0f} (best {(np.min(bests)-pred)*1440:+.0f} to {(np.max(bests)-pred)*1440:+.0f})')
print('deep-family O-C by sector (min): ' + ', '.join(f's{r["sector"]} {x:+.1f}' for r, x in zip(rows, res) if r['family'] == 'deep'))
