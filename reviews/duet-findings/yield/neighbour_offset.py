"""Where on the sky the faint-band eclipsers' missing light sits: the dip's difference image fitted as a shifted,
scaled copy of the out-of-dip image, per dip, with the shift turned into an on-sky offset through each sector's
FFI WCS. A dip on the target gives an offset near zero; a dip on a neighbour gives the neighbour's offset from the
target, in the same sky direction in every sector whatever the camera's orientation.
The TIC 398571726 test: Gaia DR3 2532597186291302272 (G 16.38, BP-RP 0.98, parallax 0.14 +- 0.07 mas) lies 3.6"
from the target (G 11.78) and could make the 5-6 ppt dip with a 40% eclipse of its own.
Dips, cutouts and the per-pixel depth map as in ffi_pixel_check.py (same cache). Controls: the other three faint-band
eclipsers (no neighbour bright enough to matter) and R423 and R596 (deep eclipsers whose eclipses are their own).
Run from the repository root (network; numpy, scipy, astropy, tess-point)."""
import sys, numpy as np
from scipy.ndimage import shift as ishift
from scipy.optimize import least_squares
from astropy.wcs import WCS
sys.path.insert(0, 'reviews/duet-findings/timing')
import ffi_times as F
# (ra, dec, T14 h, dips); same table as ffi_pixel_check.py
STARS = {398571726: (15.3228826863, -1.96811253037, 23.9, [(3, 1392.759), (30, 2132.848), (97, 3983.062)]),
         195525295: (314.022969869, 41.3135200096, 30.7, [(56, 2844.75927), (75, 3365.03707), (76, 3391.09196), (83, 3573.17619)]),
         409052032: (79.7780077147, 36.8557741106, 18.0, [(19, 1837.528), (59, 2935.768), (73, 3293.334)]),
         273812442: (189.040967781, -55.055455709, 11.0, [(11, 1601.671), (37, 2316.436), (38, 2358.503)]),
         'R423': (135.088487021631, -24.0751226919141, 2.6, [(89, 3730.6221), (109, 4329.8906)]),
         'R596': (137.633603927097, -30.4807450004206, 4.5, [(62, 2994.2001), (89, 3731.0353)])}
NEIGHBOUR = {398571726: (15.321925, -1.968250)}   # Gaia DR3 2532597186291302272 (epoch 2016)
TARGET_GAIA = {398571726: (15.322920, -1.968175)}  # Gaia DR3 2532597181995835520


def depth_map(d, t0, T14):
    t, im = d['t'], d['im'].astype(float); o = np.argsort(t); t, im = t[o], im[o]
    med = np.nanmedian(im, 0); bmask = med < np.nanpercentile(med, 30)
    im = im - np.nanmedian(im[:, bmask], axis=1)[:, None, None]
    dt = t - t0; core = np.abs(dt) < 0.42 * T14; use = core | (np.abs(dt) > 0.6 * T14)
    good = use & np.all(np.isfinite(im.reshape(len(t), -1)), axis=1)
    A = np.vstack([np.ones(good.sum()), dt[good], dt[good] ** 2, core[good].astype(float)]).T
    Y = im[good].reshape(good.sum(), -1)
    c, *_ = np.linalg.lstsq(A, Y, rcond=None)
    r = Y - A @ c; s2 = np.sum(r ** 2, 0) / (len(Y) - 4)
    oot = np.nanmedian(im[~core & (np.abs(dt) > 0.6 * T14)], 0)
    return -c[3].reshape(med.shape), np.sqrt(s2 * np.linalg.inv(A.T @ A)[3, 3]).reshape(med.shape), oot


def fit_shift(dm, de, oot, x0, y0, half=3):
    yy, xx = np.mgrid[:21, :21]
    m = (np.abs(xx - round(x0)) <= half) & (np.abs(yy - round(y0)) <= half)
    def res(p):
        return ((dm - p[0] * ishift(oot, (p[2], p[1]), order=3, mode='nearest')) / de)[m]
    a0 = np.sum(dm[m] * oot[m] / de[m] ** 2) / np.sum(oot[m] ** 2 / de[m] ** 2)
    s = least_squares(res, [a0, 0, 0], x_scale=[abs(a0), 0.1, 0.1])
    J = s.jac; cov = np.linalg.inv(J.T @ J) * max(1, np.sum(s.fun ** 2) / (m.sum() - 3))
    return s.x, np.sqrt(np.diag(cov)), np.sum(s.fun ** 2), m.sum() - 3


def sky_jacobian(w, ra, dec):
    """pixel offset per arcsec east and north at (ra, dec)"""
    p0 = w.all_world2pix([[ra, dec]], 0)[0]; e = 1 / 3600
    pe = w.all_world2pix([[ra + e / np.cos(np.radians(dec)), dec]], 0)[0]; pn = w.all_world2pix([[ra, dec + e]], 0)[0]
    return np.array([pe - p0, pn - p0]).T   # columns: east, north (pixels per arcsec)


rows = []
for tic in [int(a) if a.isdigit() else a for a in sys.argv[1:]] or STARS:
    ra, dec, T14h, ev = STARS[tic]
    tp = F.t2p(0, ra, dec); pos = {int(s): (int(c), int(k), cp, rp) for s, c, k, cp, rp in zip(tp[3], tp[4], tp[5], tp[6], tp[7])}
    for sec, t0 in ev:
        cam, ccd, cp, rp = pos[sec]
        d = F.cutout(f'TIC{tic}', sec, cam, ccd, cp, rp, [(t0 - 2.5, t0 + 2.5)], H=10, ra=ra, dec=dec, tag=f'-pix{t0:.0f}')
        keys = [k for k in F.listing(sec, cam, ccd) if t0 - 2.5 <= F.ftime(k) <= t0 + 2.5]
        w = WCS(F.hdr(keys[0])[0])
        dm, de, oot = depth_map(d, t0, T14h / 24)
        x0, y0 = float(d['x']), float(d['y'])
        (a, dx, dy), (ea, edx, edy), c2, nu = fit_shift(dm, de, oot, x0, y0)
        Jm = sky_jacobian(w, ra, dec)                      # px per arcsec (east, north)
        off = np.linalg.solve(Jm, [dx, dy]); C = np.linalg.inv(Jm); eoff = np.sqrt((C ** 2) @ np.array([edx ** 2, edy ** 2]))
        line = (f'{tic} s{sec} dip {t0:.3f}: depth scale {a * 1e3:.2f} +- {ea * 1e3:.2f} ppt; shift ({dx:+.3f}, {dy:+.3f}) +- ({edx:.3f}, {edy:.3f}) px'
                f' = {off[0]:+.2f} +- {eoff[0]:.2f}" east, {off[1]:+.2f} +- {eoff[1]:.2f}" north; chi2 {c2:.0f}/{nu}')
        if tic in NEIGHBOUR:
            (nra, ndec), (gra, gdec) = NEIGHBOUR[tic], TARGET_GAIA[tic]
            v = np.array([(nra - gra) * np.cos(np.radians(dec)) * 3600, (ndec - gdec) * 3600])
            pv = Jm @ v
            line += f'; neighbour at {v[0]:+.2f}" east, {v[1]:+.2f}" north = ({pv[0]:+.3f}, {pv[1]:+.3f}) px'
            rows.append((tic, sec, off, eoff, v))
        else:
            rows.append((tic, sec, off, eoff, None))
        print(line, flush=True)
# summary: weighted mean sky offset per star, and for TIC 398571726 the chi2 of "on target" (0) against "on neighbour" (v)
print()
for tic in dict.fromkeys(r[0] for r in rows):
    R = [r for r in rows if r[0] == tic]
    o = np.array([r[2] for r in R]); e = np.array([r[3] for r in R]); wgt = 1 / e ** 2
    mean = (o * wgt).sum(0) / wgt.sum(0); emean = 1 / np.sqrt(wgt.sum(0))
    line = f'{tic}: mean offset {mean[0]:+.2f} +- {emean[0]:.2f}" east, {mean[1]:+.2f} +- {emean[1]:.2f}" north ({len(R)} dips)'
    if R[0][4] is not None:
        v = R[0][4]
        c_t = np.sum(((o - 0) / e) ** 2); c_n = np.sum(((o - v) / e) ** 2)
        line += f'; chi2 on target {c_t:.1f}, on the neighbour {c_n:.1f} for {2 * len(R)} numbers'
    print(line)
