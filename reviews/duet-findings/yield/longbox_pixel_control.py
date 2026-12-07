"""Control for longbox_pixel_check.py: how deep do the FFI pixels' boxes come out away from the dips?

For one or two sectors per candidate (and for TIC 399188408 as a known eclipser), a 21 x 21 cutout of the whole sector is read
(timing/ffi_times.py's cutout()). The target's 3 x 3 aperture, less a per-frame background (median of the faintest
30% of the cutout), gives a light curve; the same box as longbox_pixel_check.py (quadratic baseline over
+-(D/2 + 2.5 d), core |t - t0| < 0.42 D) is fitted at the dip and at every centre 0.25 d apart that keeps the
whole fitting window inside the sector (after a P/2 harmonic at Gaia's period, the ellipsoidal light, is taken
out against a cubic, fitted away from both conjunctions), has 70% of its frames, and stays more than D from the dip. Reported: the dip's
depth, the median and the 84th and 97.7th percentiles of the off-dip depths, and the dip's rank among them.
The same is done for an annulus aperture (pixels 2-4 from the target, background-subtracted): a dip on the target
deepens the 3 x 3 light more than the annulus; a blend from a neighbour inside the annulus does the reverse.
Run from the repository root (network; numpy, pandas, astropy, tess-point).
usage: python3 reviews/duet-findings/yield/longbox_pixel_control.py"""
import sys, numpy as np
sys.path.insert(0, 'reviews/duet-findings/timing')
import ffi_times as F

HERE = 'reviews/duet-findings/yield/'
# TIC: (ra, dec, sector, dip t0 BTJD, box D in d)  dips from giant-long-box-events.csv (399188408 from tic399188408-events.csv)
# plus Gaia's period (giant-long-box.csv) and, for the harmonic, the conjunction centres of that sector (events 'tc')
CASES = [(443394909, 199.185175, -62.427827, 64, 3051.300, 2.3518, 25.2906, 3052.7307),
         (331825104, 119.880511, -16.538957, 88, 3708.625, 1.5805, 30.9446, 3707.8661),
         (126448292, 115.974500, -27.268725, 88, 3700.674, 4.0000, 58.2854, 3701.5794),
         (196915110, 277.493929, -32.115417, 91, 3793.377, 1.6505, 33.0903, 3793.0784),
         (196915110, 277.493929, -32.115417, 13, 1675.146, 1.6505, 33.0903, 1675.2992),
         (405869365, 279.013978, -46.177878, 93, 3850.336, 2.6884, 33.5162, 3850.4830),
         (405869365, 279.013978, -46.177878, 13, 1671.725, 2.6884, 33.5162, 1671.9300),
         (399188408, 163.153461, -70.150125, 64, None, 3.61, 45.14183, None)]
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)


def box(t, f, t0, D):
    w = np.abs(t - t0) < D / 2 + 2.5
    dt = t[w] - t0; core = np.abs(dt) < 0.42 * D; use = core | (np.abs(dt) > 0.6 * D)
    if use.sum() < 30 or core.sum() < 5 or (np.abs(dt[use & ~core]) > 0).sum() < 10: return np.nan, 0
    A = np.vstack([np.ones(use.sum()), dt[use], dt[use] ** 2, core[use].astype(float)]).T
    c, *_ = np.linalg.lstsq(A, f[w][use], rcond=None)
    return -c[3], use.sum()


def lightcurves(d):
    t = d['t']; o = np.argsort(t); t, im = t[o], d['im'][o].astype(float)
    ok = np.all(np.isfinite(im.reshape(len(t), -1)), axis=1); t, im = t[ok], im[ok]
    med = np.nanmedian(im, 0); bmask = med < np.nanpercentile(med, 30)
    im = im - np.nanmedian(im[:, bmask], axis=1)[:, None, None]
    x0, y0 = float(d['x']), float(d['y']); yy, xx = np.mgrid[:im.shape[1], :im.shape[2]]
    ap = (np.abs(xx - round(x0)) <= 1) & (np.abs(yy - round(y0)) <= 1)
    rr = np.hypot(xx - x0, yy - y0); ann = (rr >= 2) & (rr <= 4)
    a = im[:, ap].sum(1); b = im[:, ann].sum(1)
    return t, a / np.median(a), b / np.median(b)


def deharm(t, f, P, tc, D):
    """take out a P/2 harmonic (ellipsoidal light) against a cubic, fitted away from both conjunctions"""
    x = (t - t.mean()) / (t.max() - t.min())
    ph = 4 * np.pi * (t - tc) / P
    away = np.abs(((t - tc) + P / 4) % (P / 2) - P / 4) > 0.6 * D
    A = np.vstack([np.ones_like(t), x, x ** 2, x ** 3, np.cos(ph), np.sin(ph)]).T
    c, *_ = np.linalg.lstsq(A[away], f[away], rcond=None)
    return f - A[:, 4:] @ c[4:], np.hypot(c[4], c[5])


def run(case):
    tic, ra, dec, sec, t0, D, Pg, tc = case
    tp = F.t2p(0, ra, dec)
    pos = {int(s): (int(c), int(k), cp, rp) for s, c, k, cp, rp in zip(tp[3], tp[4], tp[5], tp[6], tp[7])}
    cam, ccd, cp, rp = pos[sec]
    d = F.cutout(f'TIC{tic}', sec, cam, ccd, cp, rp, [(0, 1e5)], H=10, ra=ra, dec=dec, tag='-lbfull')
    t, a, b = lightcurves(d)
    if t0 is None:   # TIC 399188408: the sector-64 occultation from its ephemeris
        t0 = tc = 1619.1247 + 45.14183 * round((np.median(t) - 1619.1247) / 45.14183)
    for name, f in (('3x3', a), ('annulus', b)):
        f, amp = deharm(t, f, Pg, tc, D)
        dip, n = box(t, f, t0, D)
        grid = np.arange(t.min() + D / 2 + 2.5, t.max() - D / 2 - 2.5, 0.25)
        off = []
        for c in grid:
            if abs(c - t0) <= D: continue
            v, n2 = box(t, f, c, D)
            if np.isfinite(v) and n2 >= 0.7 * n: off.append(v)
        off = np.array(off)
        rank = (off >= dip).sum()
        P_(f'{tic} s{sec} {name}: dip at {t0:.3f} {dip * 1e3:.2f} ppt; off-dip boxes (n {len(off)}) median {np.median(off) * 1e3:.2f}, '
           f'84% {np.percentile(off, 84) * 1e3:.2f}, 97.7% {np.percentile(off, 97.7) * 1e3:.2f}, max {off.max() * 1e3:.2f} ppt; '
           f'{rank} off-dip boxes as deep or deeper (P/2 harmonic {amp * 1e3:.1f} ppt removed)')


if __name__ == '__main__':
    for c in CASES:
        if sys.argv[1:] and str(c[0]) not in sys.argv[1:]: continue
        try: run(c)
        except Exception as e: P_(f'{c[0]} s{c[3]}: failed ({type(e).__name__}: {e})')
    open(HERE + 'longbox-pixel-control-output.txt', 'w').write('\n'.join(OUT) + '\n')
