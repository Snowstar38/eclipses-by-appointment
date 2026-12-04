"""Pixel-level check of the faint-band eclipsers' dips on SPOC full-frame images (cutouts read by byte range from
MAST's public bucket with timing/ffi_times.py's cutout()).
For each dip (time and duration from the star's events file), a 21 x 21 pixel cutout over +-2.5 d is fitted pixel
by pixel with a quadratic baseline plus a box over the dip's flat core (|t - t0| < 0.42 T14; ingress and egress
left out). The per-pixel depths (e/s) are averaged over the dips with inverse-variance weights. Tests:
  - the target-aperture depth (3 x 3 pixels round the target) in ppt, against the light-curve depth;
  - the depth map's centroid against the out-of-dip image centroid and the target's WCS position (pixels; 21"/px);
  - the depth map fitted as a scaled copy of the out-of-dip image over the 9 x 9 core (one free scale = the
    fractional depth of whatever star the pixels see), against the same fit with the depth confined to the
    brightest neighbour's pixels; chi2 per pixel of each.
Run from the repository root (network; numpy, astropy, tess-point). usage: python3 .../ffi_pixel_check.py [TIC ...]"""
import sys, os, numpy as np
sys.path.insert(0, 'reviews/duet-findings/timing')
import ffi_times as F
OUT = 'reviews/duet-findings/yield/'
# TIC: (ra, dec, T14 in h, [(sector, t0 BTJD), ...])  t0 from the events files (fitted dip centres)
STARS = {195525295: (314.022969869, 41.3135200096, 30.7, [(55, 2818.74438), (56, 2844.75927), (75, 3365.03707), (76, 3391.09196), (83, 3573.17619)]),
         398571726: (15.3228826863, -1.96811253037, 23.9, [(3, 1392.759), (30, 2132.848), (97, 3983.062)]),
         409052032: (79.7780077147, 36.8557741106, 18.0, [(19, 1837.528), (59, 2935.768), (73, 3293.334)]),
         273812442: (189.040967781, -55.055455709, 11.0, [(11, 1601.671), (37, 2316.436), (38, 2358.503)]),   # B dips (occultations)
         220635855: (155.6343494068091, -49.63820659565763, 69.6, [(10, 1579.76), (36, 2301.31), (63, 3022.85)]),   # B dips (occultations)
         # controls: accepted eclipsing binaries whose eclipses are their own (deep, Gaia SB1 at the eclipse period)
         'R423': (135.088487021631, -24.0751226919141, 2.6, [(89, 3730.6221), (109, 4329.8906)]),
         'R596': (137.633603927097, -30.4807450004206, 4.5, [(62, 2994.2001), (89, 3731.0353)])}


def depth_map(d, t0, T14):
    t, im = d['t'] - d['bc'] + 0.0, d['im'].astype(float)   # spacecraft time is enough here (one event, minutes)
    t = d['t']; o = np.argsort(t); t, im = t[o], im[o]
    med = np.nanmedian(im, 0); bmask = med < np.nanpercentile(med, 30)
    im = im - np.nanmedian(im[:, bmask], axis=1)[:, None, None]
    dt = t - t0; core = np.abs(dt) < 0.42 * T14; use = core | (np.abs(dt) > 0.6 * T14)
    good = use & np.all(np.isfinite(im.reshape(len(t), -1)), axis=1)
    A = np.vstack([np.ones(good.sum()), dt[good], dt[good] ** 2, core[good].astype(float)]).T
    Y = im[good].reshape(good.sum(), -1)
    c, *_ = np.linalg.lstsq(A, Y, rcond=None)
    r = Y - A @ c; s2 = np.sum(r ** 2, 0) / (len(Y) - 4)
    cov = np.linalg.inv(A.T @ A)[3, 3]
    oot = np.nanmedian(im[~core & (np.abs(dt) > 0.6 * T14)], 0)
    return -c[3].reshape(med.shape), np.sqrt(s2 * cov).reshape(med.shape), oot, core.sum(), good.sum()


for tic in [int(a) if a.isdigit() else a for a in sys.argv[1:]] or STARS:
    ra, dec, T14h, ev = STARS[tic]; T14 = T14h / 24
    tp = F.t2p(0, ra, dec); pos = {int(s): (int(c), int(k), cp, rp) for s, c, k, cp, rp in zip(tp[3], tp[4], tp[5], tp[6], tp[7])}
    D, W, O = [], [], []
    for sec, t0 in ev:
        cam, ccd, cp, rp = pos[sec]
        d = F.cutout(f'TIC{tic}', sec, cam, ccd, cp, rp, [(t0 - 2.5, t0 + 2.5)], H=10, ra=ra, dec=dec, tag=f'-pix{t0:.0f}')
        dm, de, oot, nin, nall = depth_map(d, t0, T14)
        x0, y0 = float(d['x']), float(d['y'])
        ap = (np.abs(np.arange(21)[None, :] - round(x0)) <= 1) & (np.abs(np.arange(21)[:, None] - round(y0)) <= 1)
        print(f'{tic} s{sec} dip {t0:.3f}: {nall} frames ({nin} in the core); 3x3 target-aperture depth '
              f'{dm[ap].sum() / oot[ap].sum() * 1e3:.2f} +- {np.sqrt((de[ap] ** 2).sum()) / oot[ap].sum() * 1e3:.2f} ppt')
        D.append(dm); W.append(1 / de ** 2); O.append(oot)
    D, W, O = np.array(D), np.array(W), np.array(O)
    dm = (D * W).sum(0) / W.sum(0); de = 1 / np.sqrt(W.sum(0)); oot = O.mean(0)
    yy, xx = np.mgrid[:21, :21]
    ap = (np.abs(xx - round(x0)) <= 1) & (np.abs(yy - round(y0)) <= 1)
    print(f'{tic} all dips: target-aperture depth {dm[ap].sum() / oot[ap].sum() * 1e3:.2f} +- {np.sqrt((de[ap] ** 2).sum()) / oot[ap].sum() * 1e3:.2f} ppt')
    core = (np.abs(xx - x0) <= 4.5) & (np.abs(yy - y0) <= 4.5)
    pr, pc = np.unravel_index(np.argmax(np.where(np.hypot(xx - x0, yy - y0) < 2, oot, -1e9)), oot.shape)
    c5 = (np.abs(xx - pc) <= 2) & (np.abs(yy - pr) <= 2)
    w = np.clip(oot - np.median(oot), 0, None) * c5; cx, cy = (w * xx).sum() / w.sum(), (w * yy).sum() / w.sum()
    wd = np.clip(dm, 0, None) * c5; dx, dy = (wd * xx).sum() / wd.sum(), (wd * yy).sum() / wd.sum()
    # depth-map centroid error from the pixel errors (resampled)
    bs = []
    rng = np.random.default_rng(1)
    for _ in range(300):
        z = np.clip(dm + rng.normal(0, de), 0, None) * c5; bs.append(((z * xx).sum() / z.sum(), (z * yy).sum() / z.sum()))
    print(f'   target WCS pixel ({x0:.2f}, {y0:.2f}), brightest pixel near it ({pc}, {pr}); 5x5 centroids: image ({cx:.2f}, {cy:.2f}), '
          f'depth map ({dx:.2f}, {dy:.2f}); offset {np.hypot(dx - cx, dy - cy):.2f} px ({np.hypot(dx - cx, dy - cy) * 21:.0f}"; '
          f'depth-map centroid error {np.hypot(*np.std(np.array(bs), 0)):.2f} px from the pixel noise)')
    frac = dm / np.where(oot > 0, oot, np.nan)
    print('   fractional depth (ppt) in the 3x3 round the brightest pixel: ' + ' '.join(f'{v:.2f}' for v in (frac[pr - 1:pr + 2, pc - 1:pc + 2] * 1e3).ravel()))
    m = core
    a = np.sum(dm[m] * oot[m] / de[m] ** 2) / np.sum(oot[m] ** 2 / de[m] ** 2); c2 = np.sum(((dm[m] - a * oot[m]) / de[m]) ** 2)
    print(f'   depth map = scale x image over the 9x9 core: scale {a * 1e3:.2f} ppt, chi2 {c2:.0f} for {m.sum() - 1}')
    # brightest neighbour: local maxima of the image other than the target's
    from scipy.ndimage import maximum_filter
    pk = (oot == maximum_filter(oot, 3)) & (np.hypot(xx - x0, yy - y0) > 1.5) & (oot > 5 * np.nanmedian(np.abs(oot - np.nanmedian(oot))))
    for (py, px) in sorted(zip(*np.where(pk)), key=lambda p: -oot[p])[:4]:
        nb = np.hypot(xx - px, yy - py) <= 1.5
        print(f'   neighbour peak at ({px}, {py}), {np.hypot(px - x0, py - y0) * 21:.0f}" away, peak {oot[py, px] / oot[round(y0), round(x0)]:.3f} of the target pixel: '
              f'depth in its pixels {dm[nb].sum():+.1f} +- {np.sqrt((de[nb] ** 2).sum()):.1f} e/s (target 3x3: {dm[ap].sum():+.1f} +- {np.sqrt((de[ap] ** 2).sum()):.1f})')
    np.set_printoptions(linewidth=220, precision=1, suppress=True)
    print('   depth / error map (9x9 round the target, rows = CCD rows):')
    r0, c0 = int(round(y0)), int(round(x0))
    print(np.round((dm / de)[r0 - 4:r0 + 5, c0 - 4:c0 + 5], 1))
    print('   out-of-dip image / target pixel (same 9x9):')
    print(np.round((oot / oot[r0, c0])[r0 - 4:r0 + 5, c0 - 4:c0 + 5], 3))
