"""Circular light-travel fits to the four departures that keep growing on TESS's 2026 cubes (heldout_cube_curves.py):
R2586, R2923, R1121 and R1903; and R3072, a December 20 addition with third-body timing that TESS sees again in
sectors 112-114 (timing/additions-dec20-etv-sweep.csv; its cube sectors timed the same way; R3197 and R2958 have too few sectors); and the four catalogue departures whose 2026 sectors came back toward their lines
(A167, A151, R1988, R1973), to see whether a turning orbit takes them. Light-curve primary sector means (timing/<row>-cube-vs-lc.csv) plus the cube-only sectors
moved by the primaries' cube-minus-light-curve offset (its error added), 0.5-min floor; a line plus a sinusoid on a grid of
outer periods 300-8,000 d (phase free), its amplitude then the light-travel half-amplitude. For each row: the best fit,
the periods within delta chi2 4, and the spread of the primaries those fits put at the middle of each TESS sector the
star falls in through sector 134 (tess-point; the sector's mid-time from its cube frames is not needed at this precision,
so the sector's nominal middle is used: BTJD 4,396 + 27.4 (sector - 112)).
Run from the repository root:  python3 reviews/duet-findings/timing/heldout_ltt_fits.py > reviews/duet-findings/timing/heldout-ltt-fits-output.txt"""
import os, math
import numpy as np, pandas as pd
from tess_stars2px import tess_stars2px_function_entry as s2p
HERE = os.path.dirname(os.path.abspath(__file__))
H = pd.read_csv(os.path.join(HERE, '..', '..', '..', 'catalogue', 'systems-table.csv')).set_index('row_id')


def wls(X, y, s):
    A = X/s[:, None]; c, *_ = np.linalg.lstsq(A, y/s, rcond=None); return c, float(np.sum(((y - X @ c)/s)**2))


for row in ('R2586', 'R2923', 'R1121', 'R1903', 'R3072', 'A167', 'A151', 'R1988', 'R1973'):
    D = pd.read_csv(os.path.join(HERE, f'{row.lower()}-cube-vs-lc.csv')); g = D[D.kind == 'pri']
    ov = g[g['diff'].notna()]; w = 1/ov.diff_err**2; off = float(np.sum(w*ov['diff'])/w.sum()); oe = float(1/np.sqrt(w.sum()))
    lc = g[g.lc_oc.notna()]; cb = g[g.lc_oc.isna() & g.cube_oc.notna()]
    t = np.r_[lc.lc_btjd.values, cb.btjd.values]; y = np.r_[lc.lc_oc.values, cb.cube_oc.values - off]
    s = np.hypot(np.r_[lc.lc_err.values, np.hypot(cb.cube_err.values, oe)], 0.5)
    x = H.loc[row]; P = float(x.eclipse_period_d)
    o = s2p(int(x.tic), float(x.ra_deg), float(x.dec_deg)); nxt = sorted(set(int(v) for v in o[3] if 112 <= v <= 134))
    tn = np.array([4396.0 + 27.4*(q - 112) for q in nxt])
    n = np.round((t - t.min())/P); X0 = np.column_stack([np.ones_like(t), n])
    _, cl = wls(X0, y, s)
    res = []
    for P3 in np.r_[np.arange(300, 2000, 10), np.arange(2000, 8001, 50)]:
        best = (np.inf,)
        for ph in np.arange(0, 1, 0.01):
            X = np.column_stack([X0, np.sin(2*np.pi*(t/P3 - ph))]); c, chi = wls(X, y, s)
            if chi < best[0]: best = (chi, ph, c)
        chi, ph, c = best
        nn = np.round((tn - t.min())/P)
        pred = c[0] + c[1]*nn + c[2]*np.sin(2*np.pi*(tn/P3 - ph)) if len(tn) else np.array([])
        res.append((P3, chi, abs(c[2]), pred))
    cm = min(r[1] for r in res); ok = [r for r in res if r[1] < cm + 4]; b = min(res, key=lambda r: r[1])
    print(f'{row} (TIC {int(x.tic)}, P {P:.5f} d): {len(t)} sector means {t.min():.0f}-{t.max():.0f} BTJD, line chi2 {cl:.1f} for {len(t) - 2}')
    print(f'  best circular light travel P3 {b[0]:.0f} d, half-amplitude {b[2]:.1f} min, chi2 {b[1]:.1f} for {len(t) - 5}')
    Ps = np.array([r[0] for r in ok]); As = np.array([r[2] for r in ok])
    runs = []; start = Ps[0]; prev = Ps[0]
    for p in Ps[1:]:
        step = 10 if prev < 2000 else 50
        if p - prev > step + 1e-6: runs.append((start, prev)); start = p
        prev = p
    runs.append((start, prev))
    print(f'  within chi2 +4: P3 ' + ', '.join(f'{a:.0f}-{c:.0f}' if a != c else f'{a:.0f}' for a, c in runs) +
          f' d; half-amplitude {As.min():.1f}-{As.max():.1f} min')
    if len(tn):
        pr = np.array([r[3] for r in ok])
        print('  next TESS sectors (primaries against this ephemeris, min, across those fits): ' +
              '; '.join(f's{q} {pr[:, j].min():+.0f} to {pr[:, j].max():+.0f}' for j, q in enumerate(nxt)))
    else: print('  no TESS sector 112-134')
