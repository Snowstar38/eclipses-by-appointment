"""Does the eclipse move with the target or with the ASAS-SN neighbour?

The house's refolded ASAS-SN pass over the 119 probables (reviews/2026-12-11-fable51-run100-refold/) puts the
deeper ASAS-SN dip on a neighbour, not the target, for R506 (neighbour 6.1" away, g 17.18), R665 (23.1", g 15.30)
and R771 (11.4", V 15.49). The full-frame-image census places all three on the target, but its test is pixel-level
(21" pixels) and cannot separate a source 6-23" away. Two checks here:

1. Flux budget. The neighbour can only supply the TESS eclipse if it dims by depth x (1 + f) / f of its own light,
   f being its TESS flux over the target's. f is bounded from the ASAS-SN magnitude with T >= mag - 3 (redder than
   any star but a late M dwarf); the tabled depth and TESS magnitude come from catalogue/systems-table.csv.
2. Difference-image position. In each 2026 sector with a predicted primary (ffi-coverage.csv; review ephemerides of
   ffi_ephemeris_test.py; in-eclipse |t - T| < w and out-of-eclipse D/2 + 0.03 to D/2 + 0.3 d, as in
   neighbour_census.py), a circular 2-D Gaussian plus constant is fitted to the 5 x 5 pixels of the mean difference
   image (out - in) round the target pixel, and its centre is turned into sky arcseconds from the target's catalogue
   position with the cube's WCS (neighbour_check.sky). The component along the target-to-neighbour direction is ~ 0
   if the target eclipses and ~ the separation if the neighbour does; the component across it measures the scatter
   (fit and WCS) on a source that sits on neither axis. The out-of-eclipse image's own centre is printed too: it is
   pulled by every blended star and is not used as the reference.

Neighbour positions are read from the ASAS-SN names (AV3_hhmmss.ss-ddmmss.s).

Run from the repository root: python3 reviews/duet-findings/ffi-pixels/asassn_neighbours.py   (network; numpy, pandas)
Writes asassn-neighbours.csv and asassn-neighbours-output.txt here."""
import os, sys, re, warnings
import numpy as np, pandas as pd
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'novelty'))
import ffi_ephemeris_test as T, neighbour_check as NC, neighbour_census as N
OUT = []
def P_(s=''): print(s, flush=True); OUT.append(s)
ROWS = {'R506': ('AV3_135753.84-625751.7', 17.18, 'g'), 'R665': ('AV3_142046.94-695032.2', 15.30, 'g'),
        'R771': ('AV3_145436.36-673047.6', 15.49, 'V')}


def name_pos(n):
    m = re.match(r'AV3_(\d\d)(\d\d)(\d\d\.\d+)([+-])(\d\d)(\d\d)(\d\d\.\d+)', n); g = m.groups()
    ra = 15 * (int(g[0]) + int(g[1]) / 60 + float(g[2]) / 3600)
    dec = (1 if g[3] == '+' else -1) * (int(g[4]) + int(g[5]) / 60 + float(g[6]) / 3600)
    return ra, dec


def cen(img, rc, h=2):
    """Centre of a circular 2-D Gaussian plus constant fitted to the 5 x 5 pixels round the target pixel."""
    from scipy.optimize import curve_fit
    r, c = int(round(rc[0])), int(round(rc[1])); b = img[r - h:r + h + 1, c - h:c + h + 1]
    yy, xx = np.mgrid[r - h:r + h + 1, c - h:c + h + 1]
    g = lambda X, a, y0, x0, s, k: a * np.exp(-((X[0] - y0) ** 2 + (X[1] - x0) ** 2) / (2 * s * s)) + k
    try:
        p, _ = curve_fit(g, (yy.ravel(), xx.ravel()), b.ravel(), p0=[b.max(), rc[0], rc[1], 0.8, 0], maxfev=5000)
        return np.array([p[1], p[2]]) if abs(p[1] - rc[0]) < h and abs(p[2] - rc[1]) < h else np.array([np.nan, np.nan])
    except Exception:
        return np.array([np.nan, np.nan])


def main():
    S = pd.read_csv('catalogue/systems-table.csv').set_index('row_id'); S['primary_depth_ppt'] = pd.to_numeric(S.primary_depth_ppt, errors='coerce'); S['tess_mag'] = pd.to_numeric(S.tess_mag, errors='coerce')
    cov = pd.read_csv(os.path.join(HERE, 'ffi-coverage.csv')); E = T.ephemerides(); rows = []
    for rid, (nm, mag, band) in ROWS.items():
        s = S.loc[rid]; ra, dec = s.ra_deg, s.dec_deg; nra, ndec = name_pos(nm)
        dE = (nra - ra) * 3600 * np.cos(np.radians(dec)); dN = (ndec - dec) * 3600; sep = np.hypot(dE, dN); u = np.array([dE, dN]) / sep
        f = 10 ** (-0.4 * (mag - 3 - s.tess_mag)); need = s.primary_depth_ppt / 1e3 * (1 + f) / f
        P_(f'{rid} TIC {s.tic}: T {s.tess_mag:.2f}, tabled {s.primary_depth_ppt:.0f} ppt; neighbour {nm} {band} {mag:.2f} at '
           f'{sep:.1f}" (E {dE:+.1f}, N {dN:+.1f}); flux ratio <= {f:.3f}, so it would have to dim by >= {need:.2f} of its light')
        z = E.loc[rid]
        D0 = z.primary_duration_h / 24 if np.isfinite(z.primary_duration_h) and z.primary_duration_h > 0 else np.nan
        w = max(0.015, 0.3 * D0) if np.isfinite(D0) else 0.02; D = D0 if np.isfinite(D0) else float(np.clip(0.15 * z.P, 0.15, 1.0))
        for _, x in cov[(cov.review_id == rid)].iterrows():
            cb = NC.cube(int(x.sector), ra, dec)
            if cb is None: P_(f'  s{int(x.sector)}: no 10-min cube cutout'); continue
            t, fl, rc, wcs, (r0, c0) = cb; acc = 0; oo = 0; n = 0
            for c, i, o in N.epochs(t, z.P, z.t0, w, D):
                m = fl[:, :, o].mean(axis=2); d = m - fl[:, :, i].mean(axis=2); acc = acc + d; oo = oo + m; n += 1
            if not n: P_(f'  s{int(x.sector)}: no eclipse with baseline'); continue
            d, oo = acc / n, oo / n
            td, te, ne = N.depth(t, N.ap(fl, rc, 1.6), z.P, z.t0, w, D)

            def arcsec(dp):
                pr = np.array(rc) + np.array([r0, c0]) + dp; ref = np.array(rc) + np.array([r0, c0])
                a = NC.sky(wcs, ra, dec, pr); b = NC.sky(wcs, ra, dec, ref); return np.array([a[0] - b[0], a[1] - b[1]])
            dabs = arcsec(cen(d, rc) - np.array(rc)); iabs = arcsec(cen(oo, rc) - np.array(rc)); v = np.array([-u[1], u[0]])
            da, dx, ia, ix = dabs @ u, dabs @ v, iabs @ u, iabs @ v
            P_(f'  s{int(x.sector)}: {ne} eclipses, target aperture {td:.1f} +- {te:.1f} ppt; difference centre {da:+.1f}" along the '
               f'neighbour direction (neighbour at +{sep:.1f}"), {dx:+.1f}" across; out-of-eclipse image {ia:+.1f}", {ix:+.1f}"')
            rows.append(dict(review_id=rid, sector=int(x.sector), n_ecl=ne, tgt_ppt=td, tgt_err=te, sep_arcsec=sep,
                             diff_along_abs=da, diff_across_abs=dx, img_along_abs=ia, img_across_abs=ix, flux_ratio_max=f, depth_needed=need))
    R = pd.DataFrame(rows)
    P_(f'difference centres, all sectors: along the neighbour rms {np.sqrt((R.diff_along_abs ** 2).mean()):.1f}", across rms '
       f'{np.sqrt((R.diff_across_abs ** 2).mean()):.1f}"; the neighbours sit {R.sep_arcsec.min():.1f}-{R.sep_arcsec.max():.1f}" away')
    R.to_csv(os.path.join(HERE, 'asassn-neighbours.csv'), index=False, float_format='%.4f')
    open(os.path.join(HERE, 'asassn-neighbours-output.txt'), 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()
