"""Pixel-level check of the long-box candidates' dips at Gaia's conjunctions (giant_long_box.py) on SPOC full-frame
images, cut out by byte range from MAST's public bucket with timing/ffi_times.py's cutout().

For each dip (centre and box duration from giant-long-box-events.csv), a 21 x 21 pixel cutout over the dip +- (D/2 + 2.5 d)
is fitted pixel by pixel with a quadratic baseline plus a box over the dip's core (|t - t0| < 0.42 D; ingress and
egress left out). Per-pixel depths (in units of the target aperture's out-of-dip flux) are averaged over the star's dips with inverse-variance weights. Reported:
  - the 3 x 3 target-aperture depth (ppt), each dip and all together;
  - the depth map's flux-weighted centroid, each dip and together (sectors differ in orientation, so the
    per-dip offsets are the cleaner test) (positive depth only, 7 x 7 core) against the out-of-dip image centroid,
    in arcsec (21"/px);
  - the depth map fitted as a scaled copy of the out-of-dip image over the 9 x 9 core (one scale = the fractional
    depth of the star the pixels see) and its chi2 per pixel, against the same fit using only the pixels nearer to the
    brightest other peak than to the target (a blend from it puts the depth there).
Run from the repository root (network; numpy, pandas, astropy, tess-point).
usage: python3 reviews/duet-findings/yield/longbox_pixel_check.py [TIC ...]"""
import sys, numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
import ffi_times as F

HERE = 'reviews/duet-findings/yield/'
COORD = {443394909: (199.185175, -62.427827), 331825104: (119.880511, -16.538957), 126448292: (115.974500, -27.268725),
         196915110: (277.493929, -32.115417), 405869365: (279.013978, -46.177878)}
# kinds read: the conjunction(s) that made each a candidate, plus 331825104's A and 126448292's A box
KINDS = {443394909: ['B'], 331825104: ['A', 'B'], 126448292: ['A', 'B'], 196915110: ['B', 'A'], 405869365: ['B']}
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)


def depth_map(d, t0, D):
    t = d['t']; o = np.argsort(t); t, im = t[o], d['im'][o].astype(float)
    med = np.nanmedian(im, 0); bmask = med < np.nanpercentile(med, 30)
    im = im - np.nanmedian(im[:, bmask], axis=1)[:, None, None]
    dt = t - t0; core = np.abs(dt) < 0.42 * D; use = core | (np.abs(dt) > 0.6 * D)
    good = use & np.all(np.isfinite(im.reshape(len(t), -1)), axis=1)
    A = np.vstack([np.ones(good.sum()), dt[good], dt[good] ** 2, core[good].astype(float)]).T
    Y = im[good].reshape(good.sum(), -1)
    c, *_ = np.linalg.lstsq(A, Y, rcond=None)
    r = Y - A @ c; s2 = np.sum(r ** 2, 0) / (len(Y) - 4)
    cov = np.linalg.inv(A.T @ A)[3, 3]
    oot = np.nanmedian(im[(~core) & (np.abs(dt) > 0.6 * D) & np.all(np.isfinite(im.reshape(len(t), -1)), axis=1)], 0)
    return -c[3].reshape(med.shape), np.sqrt(s2 * cov).reshape(med.shape), oot, int((core & good).sum()), int(good.sum())


def centroid(img, x0, y0, h=3):
    yy, xx = np.mgrid[:img.shape[0], :img.shape[1]]
    m = (np.abs(xx - round(x0)) <= h) & (np.abs(yy - round(y0)) <= h)
    w = np.where(m, np.clip(img, 0, None), 0)
    return (w * xx).sum() / w.sum(), (w * yy).sum() / w.sum()


def scale_fit(dm, de, oot, m):
    a = oot[m]; b = dm[m]; w = 1 / de[m] ** 2
    s = (w * a * b).sum() / (w * a * a).sum()
    return s, (w * (b - s * a) ** 2).sum() / m.sum()


def run(tic):
    ra, dec = COORD[tic]
    ev = pd.read_csv(HERE + 'giant-long-box-events.csv').drop_duplicates()
    ev = ev[(ev.tic == tic) & ev.kind.isin(KINDS[tic])]
    tp = F.t2p(0, ra, dec)
    pos = {int(s): (int(c), int(k), cp, rp) for s, c, k, cp, rp in zip(tp[3], tp[4], tp[5], tp[6], tp[7])}
    for kind in KINDS[tic]:
        D, W, O = [], [], []
        for _, r in ev[ev.kind == kind].iterrows():
            sec, t0, Dd = int(r.sector), float(r.t), float(r.dur)
            if sec not in pos: P_(f'{tic} {kind} s{sec}: not on silicon by tess-point'); continue
            cam, ccd, cp, rp = pos[sec]
            try:
                d = F.cutout(f'TIC{tic}', sec, cam, ccd, cp, rp, [(t0 - Dd / 2 - 2.5, t0 + Dd / 2 + 2.5)], H=10, ra=ra, dec=dec,
                             tag=f'-lb{t0:.0f}')
            except Exception as e:
                P_(f'{tic} {kind} s{sec} {t0:.2f}: no cutout ({type(e).__name__}: {e})'); continue
            dm, de, oot, nin, nall = depth_map(d, t0, Dd)
            x0, y0 = float(d['x']), float(d['y'])
            if dm.shape != (21, 21): P_(f'{tic} {kind} s{sec}: cutout at the CCD edge {dm.shape}, skipped'); continue
            yy, xx = np.mgrid[:21, :21]
            ap = (np.abs(xx - round(x0)) <= 1) & (np.abs(yy - round(y0)) <= 1)
            P_(f'{tic} {kind} s{sec} dip {t0:.3f} (D {Dd * 24:.0f} h, light curve {r.depth:.1f} ppt): {nall} frames, {nin} in the core; '
               f'3x3 depth {dm[ap].sum() / oot[ap].sum() * 1e3:.2f} +- {np.sqrt((de[ap] ** 2).sum()) / oot[ap].sum() * 1e3:.2f} ppt; '
               f'depth-map centroid {np.hypot(*np.subtract(centroid(dm, x0, y0), centroid(oot, x0, y0))) * 21:.1f}" from the out-of-dip one')
            f0 = oot[ap].sum()   # every map in units of the target aperture's out-of-dip flux, so sectors combine
            D.append(dm / f0); W.append((f0 / de) ** 2); O.append(oot / f0)
        if not D: continue
        D, W, O = np.array(D), np.array(W), np.array(O)
        dm = (D * W).sum(0) / W.sum(0); de = 1 / np.sqrt(W.sum(0)); oot = O.mean(0)
        cx, cy = centroid(dm, x0, y0); ox, oy = centroid(oot, x0, y0)
        core = (np.abs(xx - round(x0)) <= 4) & (np.abs(yy - round(y0)) <= 4)
        s, chi = scale_fit(dm, de, oot, core)
        # brightest other peak in the 9 x 9 core, at least 2 px from the target
        o2 = np.where(core & (np.hypot(xx - x0, yy - y0) >= 2), oot, -np.inf)
        py, px = np.unravel_index(np.argmax(o2), o2.shape)
        near = core & (np.hypot(xx - px, yy - py) < np.hypot(xx - x0, yy - y0))
        sn, chin = scale_fit(dm, de, oot, near)
        P_(f'{tic} {kind} all ({len(D)} dips): depth-map centroid {np.hypot(cx - ox, cy - oy) * 21:.1f}" from the out-of-dip '
           f'centroid (dx {(cx - ox) * 21:+.1f}", dy {(cy - oy) * 21:+.1f}"); target at {np.hypot(ox - x0, oy - y0) * 21:.1f}" from it; '
           f'3x3 depth {dm[ap].sum() * 1e3:.2f} +- {np.sqrt((de[ap] ** 2).sum()) * 1e3:.2f} ppt; scaled-image fit over 9x9: {s * 1e3:.2f} ppt, chi2/px {chi:.2f}; '
           f'pixels nearer the brightest other peak ({(px - x0) * 21:+.0f}", {(py - y0) * 21:+.0f}"; {o2[py, px] / oot[round(y0), round(x0)]:.2f} of the target pixel): '
           f'scale {sn / s:.2f} of the core value, chi2/px {chin:.2f}')


if __name__ == '__main__':
    for t in [int(a) for a in sys.argv[1:]] or COORD:
        run(t)
    open(HERE + 'longbox-pixel-check-output.txt', 'w').write('\n'.join(OUT) + '\n')
