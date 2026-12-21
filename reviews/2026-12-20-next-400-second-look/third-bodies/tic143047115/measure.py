"""TIC 143047115: every eclipse from the TESS full-frame cubes (sectors 36, 63, 100: the only sectors of 1-111 whose cubes
hold the star; in sector 9 it fell in the gap between CCDs 3 and 4 of camera 1).
Photometry: 25 x 25 pixel cutout, background = per-frame median of the faintest quarter of pixels, frames with no quality
bit; cube mid-times (TSTART+TSTOP)/2 moved from the CCD reference pixel to the star (no BARYCORR added).
Three light curves: (a) 3 x 3 pixels on the star, (b) the same divided by a 3 x 3 aperture on the equal-brightness
neighbour 74 arcsec away, (c) a box holding both stars (pointing-insensitive; deficit in e-/s).
Per eclipse: raised-cosine dip (centre, depth, full width T14 free) times a local baseline, fitted over a set of 24
baseline variants (aperture a/b/c; polynomial order 1-3; window +-1.0/1.5 d; neighbour flux as a regressor).
Reported value = median over the variants of aperture (a) and (b); t/depth/T14 errors = statistical (residual rms,
red-noise scaled) and systematic (spread over variants) in quadrature. Depths of (a),(b) are corrected for the
neighbour's light in the aperture (mirror-aperture estimate). Injections of the fitted dips at 12 empty places per
sector give an independent error check (injection.csv; their robust scatter is in events.csv as inj_*_err: use the\nlarger of the two errors). A long-box scan of each sector at fixed widths looks for
any other dip (scan.csv), in particular at the other conjunction (phase 0.532 of the eclipse ephemeris from Gaia).
Run from the repository root: python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic143047115/measure.py
(numpy, scipy; network on first run, cutouts cached in ~/.cache/eba-tess/tic143047115). Writes events.csv,
events-variants.csv, injection.csv, scan.csv, lightcurves.csv.gz beside this file."""
import os, sys, json, gzip
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..', '..')
for p in ('duet-findings/ffi-pixels', 'duet-findings/novelty', '2026-12-19-dr4-fold-review/scripts'):
    sys.path.insert(0, os.path.join(R, p))
RA, DEC = 167.665201522605, -9.27818155481967
P0, T0 = 13.877354, 3021.48711            # first-round ephemeris, used only to place windows
CACHE = os.path.expanduser('~/.cache/eba-tess/tic143047115'); SIZE = 25; H = 12
TP = {36: (12, 12), 63: (12, 12), 100: (12, 12)}; NP = {36: (10, 14), 63: (10, 14), 100: (12, 16)}
BOX = {36: (8, 14, 10, 16), 63: (8, 14, 10, 16), 100: (10, 14, 10, 18)}   # x0, x1, y0, y1 of the box holding both stars
FTOT = 15000 * 10 ** (-0.4 * (12.2095 - 10))      # e-/s for Tmag 12.21


def cutout(s):
    p = f'{CACHE}/cut-s{s:04d}.npz'
    if not os.path.exists(p):
        import ffi_wcs as FW, tess_cube as TC, eclib as E, concurrent.futures as cf
        os.makedirs(CACHE, exist_ok=True)
        cam, ccd, col, row = FW.locate(s, RA, DEC)[0]
        url = f'{TC.B}tess-s{s:04d}-{cam}-{ccd}-cube.fits'; L = TC.layout(url); T = TC.times(url, L)
        n1, N, ncol, nrow = L['n']; col0, row0 = int(round(col)) - H, int(round(row)) - H
        def one(j):
            a = L['data'] + 4 * n1 * N * ((row0 + j) * ncol + col0)
            return np.frombuffer(TC.get(url, a, a + 4 * n1 * N * SIZE), '>f4').reshape(SIZE, N, n1)
        with cf.ThreadPoolExecutor(8) as ex: c = np.stack(list(ex.map(one, range(SIZE)))).astype(np.float32)
        t = (T['TSTART'] + T['TSTOP']) / 2; w = FW.cube_meta(s, cam, ccd)['wcs']
        tb = t + (E.bary_delay(t, RA, DEC) - E.bary_delay(t, w['CRVAL1'], w['CRVAL2']))
        np.savez_compressed(p, flux=c[..., 0], t=tb, q=T.get('DQUALITY', np.zeros(len(t))),
                            meta=json.dumps(dict(s=s, cam=cam, ccd=ccd, col=col, row=row, col0=col0, row0=row0)))
    return np.load(p)


def curves(s):
    z = cutout(s); c = z['flux'].astype(float); q = z['q']; t = z['t']
    ok = (q == 0) & np.isfinite(c).all(axis=(0, 1)) & np.isfinite(t)
    med = np.median(c[:, :, ok], axis=2); faint = med <= np.percentile(med, 25)
    bkg = np.median(c[faint], axis=0); cb = c - bkg[None, None, :]; medb = np.median(cb[:, :, ok], axis=2)
    def ap(x, y): return cb[y - 1:y + 2, x - 1:x + 2].sum(axis=(0, 1))
    def apm(x, y): return medb[y - 1:y + 2, x - 1:x + 2].sum()
    ft, fn = ap(*TP[s]), ap(*NP[s]); x0, x1, y0, y1 = BOX[s]; fb = cb[y0:y1 + 1, x0:x1 + 1].sum(axis=(0, 1))
    contam, fitpar = two_star(medb, TP[s], NP[s])
    ok &= np.isfinite(ft) & (ft > 0)
    t, ft, fn, fb, bkg = t[ok], ft[ok], fn[ok], fb[ok], bkg[ok]
    cad = np.median(np.diff(t)) * 1440
    if cad < 5:                                   # 200-s frames -> 10-min means (three frames), keeping gaps
        k = np.floor((t - t[0]) / (600.0 / 86400)).astype(int); u, inv, cnt = np.unique(k, return_inverse=True, return_counts=True)
        g = lambda a: np.bincount(inv, a) / cnt
        t, ft, fn, fb, bkg = g(t), g(ft), g(fn), g(fb), g(bkg); keep = cnt >= 2
        t, ft, fn, fb, bkg = t[keep], ft[keep], fn[keep], fb[keep], bkg[keep]
    return dict(t=t, ft=ft, fn=fn, fb=fb, bkg=bkg, contam=float(contam), fit=fitpar, mft=np.median(ft), mfn=np.median(fn), mfb=np.median(fb))


def two_star(img, tp, npk):
    """Neighbour's share of the light in the target's 3 x 3 aperture, from two pixel-integrated Gaussians of one shape
    fitted to the median image around the pair (the image's other faint stars are outside the fitted pixels)."""
    from scipy.optimize import least_squares
    from scipy.special import erf
    x0, x1 = min(tp[0], npk[0]) - 2, max(tp[0], npk[0]) + 2; y0, y1 = min(tp[1], npk[1]) - 2, max(tp[1], npk[1]) + 2
    sub = img[y0:y1 + 1, x0:x1 + 1]; yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
    def g(x, y, cx, cy, sx, sy):
        fx = 0.5 * (erf((x + 0.5 - cx) / (np.sqrt(2) * sx)) - erf((x - 0.5 - cx) / (np.sqrt(2) * sx)))
        fy = 0.5 * (erf((y + 0.5 - cy) / (np.sqrt(2) * sy)) - erf((y - 0.5 - cy) / (np.sqrt(2) * sy)))
        return fx * fy
    def model(p, x, y):
        return p[0] * g(x, y, p[1], p[2], p[7], p[8]) + p[3] * g(x, y, p[4], p[5], p[7], p[8]), p[6]
    def res(p):
        a, c = model(p, xx, yy); return (a + c - sub).ravel()
    p0 = [2000, tp[0], tp[1], 2200, npk[0], npk[1], 5, 0.9, 0.9]
    p = least_squares(res, p0).x
    ys, xs = np.mgrid[tp[1] - 1:tp[1] + 2, tp[0] - 1:tp[0] + 2]
    ft_ = (p[0] * g(xs, ys, p[1], p[2], p[7], p[8])).sum(); fn_ = (p[3] * g(xs, ys, p[4], p[5], p[7], p[8])).sum()
    resid = np.abs(res(p)).sum() / sub.sum()
    return float(fn_ / (ft_ + fn_)), dict(A_t=p[0], x_t=p[1], y_t=p[2], A_n=p[3], x_n=p[4], y_n=p[5], sx=p[7], sy=p[8], ee_3x3=ft_ / p[0], resid_frac=resid)


def smooth(t, y, w=0.125):
    out = np.empty_like(y)
    for i in range(len(t)):
        m = np.abs(t - t[i]) < w; out[i] = np.median(y[m])
    return out


def shape(t, tc, T14):
    x = (t - tc) / T14
    return np.where(np.abs(x) < 0.5, 0.5 * (1 + np.cos(2 * np.pi * x)), 0.0)


def fit_event(t, y, tc0, order, extra=None, tcs=None, Ts=None, fixT=None):
    """y = poly(t) [+ extra regressors] - D * shape. Grid over (tc, T14); returns best and chi2 map."""
    x = (t - tc0); B = [x ** k for k in range(order + 1)]
    if extra is not None: B += list(extra)
    B = np.array(B).T; Q, _ = np.linalg.qr(B)
    yr = y - Q @ (Q.T @ y)
    tcs = tc0 + np.arange(-4, 4.001, 1 / 30) / 24 if tcs is None else tcs
    Ts = (np.arange(3.0, 14.01, 0.25) / 24 if fixT is None else np.array([fixT])) if Ts is None else Ts
    best = None; chi = np.empty((len(Ts), len(tcs))); Dm = np.empty_like(chi)
    for i, T in enumerate(Ts):
        S = shape(t[:, None], tcs[None, :], T); Sr = S - Q @ (Q.T @ S)
        ss = (Sr * Sr).sum(axis=0); sy = Sr.T @ yr
        D = -np.where(ss > 0, sy / np.maximum(ss, 1e-30), 0); chi[i] = (yr * yr).sum() - np.where(ss > 0, sy ** 2 / np.maximum(ss, 1e-30), 0); Dm[i] = D
    i, j = np.unravel_index(np.argmin(chi), chi.shape)
    npar = B.shape[1] + 3; dof = len(t) - npar; s2 = chi[i, j] / dof
    res = yr + Dm[i, j] * (shape(t, tcs[j], Ts[i]) - Q @ (Q.T @ shape(t, tcs[j], Ts[i])))
    nb = 6; m = len(res) // nb                    # red noise: rms of 1-h means against white expectation
    beta = max(1.0, np.std(res[:m * nb].reshape(m, nb).mean(axis=1)) / (np.std(res) / np.sqrt(nb))) if m > 5 else 1.0
    s2 *= beta ** 2
    okm = chi - chi[i, j] <= s2
    tc_err = (tcs[okm.any(axis=0)].max() - tcs[okm.any(axis=0)].min()) / 2
    T_err = (Ts[okm.any(axis=1)].max() - Ts[okm.any(axis=1)].min()) / 2 if len(Ts) > 1 else 0.0
    Sr = shape(t, tcs[j], Ts[i]); Sr = Sr - Q @ (Q.T @ Sr); D_err = np.sqrt(s2 / (Sr * Sr).sum())
    Dl = Dm[okm]; D_err = max(D_err, (Dl.max() - Dl.min()) / 2)
    return dict(tc=tcs[j], tc_err=max(tc_err, 1 / 60 / 24), T14=Ts[i], T14_err=max(T_err, 0.125 / 24), D=Dm[i, j], D_err=D_err, rms=np.sqrt(chi[i, j] / dof), beta=beta,
                snr=Dm[i, j] / D_err)


VARIANTS = [(a, o, w, nb) for a in 'abc' for o in (1, 2, 3) for w in (1.0, 1.5) for nb in ((0, 1) if a == 'a' else (0,))]


def series(c, a):
    """light curve in units where a dip of depth d (fraction of the target's own light) reads d"""
    if a == 'a': return c['ft'] / c['mft'] / (1 - c['contam'])
    if a == 'b': return c['ft'] / c['fn'] * c['mfn'] / c['mft'] / (1 - c['contam'])
    return c['fb'] / FTOT


def measure(c, tc0, variants=VARIANTS, **kw):
    out = []
    for a, o, w, nb in variants:
        m = np.abs(c['t'] - tc0) < w
        if m.sum() < 60: continue
        t = c['t'][m]; y = series(c, a)[m]
        extra = [smooth(t, c['fn'][m] / c['mfn']) - 1] if nb else None
        r = fit_event(t, y, tc0, o, extra, **kw); r.update(ap=a, order=o, win=w, nbreg=nb); out.append(r)
    return out


def summarise(v):
    g = [r for r in v if r['ap'] in 'ab']; q = lambda k: np.array([r[k] for r in g])
    o = {}
    for k, e in (('tc', 'tc_err'), ('D', 'D_err'), ('T14', 'T14_err')):
        val = np.median(q(k)); sys_ = 1.4826 * np.median(np.abs(q(k) - val)); st = np.median(q(e))
        o[k] = val; o[k + '_stat'] = st; o[k + '_sys'] = sys_; o[k + '_err'] = np.hypot(st, sys_)
    c = [r for r in v if r['ap'] == 'c']
    o['D_box'] = np.median([r['D'] for r in c]); o['D_box_err'] = np.hypot(np.median([r['D_err'] for r in c]), np.std([r['D'] for r in c]))
    o['T14_box'] = np.median([r['T14'] for r in c]); o['tc_box'] = np.median([r['tc'] for r in c])
    return o


if __name__ == '__main__':
    import csv
    rows, vrows, inj, scan = [], [], [], []
    lc = gzip.open(os.path.join(HERE, 'lightcurves.csv.gz'), 'wt'); lc.write('sector,btjd,target3x3,neighbour3x3,box_e_per_s,background\n')
    for s in (36, 63, 100):
        c = curves(s); t = c['t']
        for i in range(len(t)): lc.write(f"{s},{t[i]:.6f},{c['ft'][i] / c['mft']:.5f},{c['fn'][i] / c['mfn']:.5f},{c['fb'][i]:.1f},{c['bkg'][i]:.2f}\n")
        print(f"s{s}: {len(t)} points {t[0]:.3f}-{t[-1]:.3f}; 3x3 {c['mft']:.0f} e/s, neighbour {c['mfn']:.0f}, box {c['mfb']:.0f}; neighbour light in the aperture {c['contam']:.3f}; two-star fit {({k: round(float(v), 3) for k, v in c['fit'].items()})}", flush=True)
        ns = np.round((t - T0) / P0); evs = [n for n in sorted(set(ns)) if t.min() + 0.4 < T0 + n * P0 < t.max() - 0.4]
        fits = {}
        for n in evs:
            tc0 = T0 + n * P0; v = measure(c, tc0); o = summarise(v); fits[n] = o
            for r in v: vrows.append(dict(sector=s, cycle=int(n), **{k: (round(x, 6) if isinstance(x, float) else x) for k, x in r.items()}))
            # second method: bisector-free check = same fit on the pointing-insensitive box (ap c), reported alongside
            rows.append(dict(sector=s, product='FFI cube 3x3 (own photometry)', kind='occultation (conjunction B)', cycle=int(n), t_mid=round(o['tc'], 5),
                             t_err_min=round(o['tc_err'] * 1440, 1), depth_ppt=round(o['D'] * 1e3, 2), depth_err=round(o['D_err'] * 1e3, 2),
                             T14_h=round(o['T14'] * 24, 2), T14_err=round(o['T14_err'] * 24, 2), depth_box_ppt=round(o['D_box'] * 1e3, 2),
                             depth_box_err=round(o['D_box_err'] * 1e3, 2), T14_box_h=round(o['T14_box'] * 24, 2), t_mid_box=round(o['tc_box'], 5),
                             t_stat_min=round(o['tc_stat'] * 1440, 1), t_sys_min=round(o['tc_sys'] * 1440, 1), depth_stat=round(o['D_stat'] * 1e3, 2),
                             depth_sys=round(o['D_sys'] * 1e3, 2), flags=''))
            print('  ', rows[-1], flush=True)
        # injections: the sector's mean fitted dip at 12 places at least 1.2 d from an eclipse
        Dm = np.mean([fits[n]['D'] for n in evs]); Tm = np.mean([fits[n]['T14'] for n in evs])
        rng = np.random.default_rng(s); cand = [x for x in np.arange(t.min() + 1.2, t.max() - 1.2, 0.37) if min(abs(x - (T0 + n * P0)) for n in evs) > 1.5 and (np.abs(t - x) < 0.3).sum() > 60]
        for x in cand[::max(1, len(cand) // 12)][:12]:
            c2 = dict(c); dip = 1 - Dm * shape(t, x, Tm) * (1 - c['contam']); c2['ft'] = c['ft'] * dip; c2['fb'] = c['fb'] - Dm * shape(t, x, Tm) * FTOT
            v0 = measure(c, x, [('a', 2, 1.0, 0), ('b', 2, 1.0, 0)], fixT=Tm, tcs=np.array([x]))
            o = summarise(measure(c2, x, [vv for vv in VARIANTS if vv[1] == 2]))
            inj.append(dict(sector=s, t_inj=round(x, 3), depth_in=round(Dm * 1e3, 2), T14_in=round(Tm * 24, 2), depth_out=round(o['D'] * 1e3, 2), T14_out=round(o['T14'] * 24, 2),
                            dt_min=round((o['tc'] - x) * 1440, 1), depth_no_injection=round(np.mean([r['D'] for r in v0]) * 1e3, 2), depth_box_out=round(o['D_box'] * 1e3, 2)))
        # scan for any dip, widths 6, 9 and 14 h, on aperture (b), order-2 baseline +-1.2 d
        for x in np.arange(t.min() + 0.5, t.max() - 0.5, 1 / 12):
            m = np.abs(t - x) < 1.2
            if (np.abs(t - x) < 0.15).sum() < 20 or m.sum() < 150: continue
            for Tw in (6, 9, 14):
                r = fit_event(t[m], series(c, 'b')[m], x, 2, None, tcs=np.array([x]), fixT=Tw / 24)
                scan.append(dict(sector=s, btjd=round(x, 4), width_h=Tw, depth_ppt=round(r['D'] * 1e3, 3), err_ppt=round(r['D_err'] * 1e3, 3), phase=round(((x - T0) / P0) % 1, 4)))
    lc.close()
    mad = lambda x: 1.4826 * np.median(np.abs(np.array(x) - np.median(x)))
    FL = {(36, -52): 'momentum dump 0.9-0.4 h before mid-eclipse (frames flagged); time and width weak', (63, 0): 'no frames 7-1 h before mid-eclipse (ingress missing)',
          (100, 76): 'curved baseline (start of sector)'}
    for r in rows:                                   # injection-based errors of the sector (robust scatter of 12 recoveries)
        q = [x for x in inj if x['sector'] == r['sector']]
        r['inj_depth_err'] = round(mad([x['depth_out'] for x in q]), 2); r['inj_T14_err'] = round(mad([x['T14_out'] for x in q]), 2); r['inj_t_err_min'] = round(mad([x['dt_min'] for x in q]), 1)
        r['flags'] = FL.get((r['sector'], r['cycle']), '')
    for name, rr in (('events.csv', rows), ('events-variants.csv', vrows), ('injection.csv', inj), ('scan.csv', scan)):
        with open(os.path.join(HERE, name), 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rr[0].keys())); w.writeheader(); w.writerows(rr)
    for s in (36, 63, 100):
        q = [r for r in inj if r['sector'] == s]
        print(f"injections s{s}: in {q[0]['depth_in']} ppt {q[0]['T14_in']} h -> out depth {np.mean([r['depth_out'] for r in q]):.2f} +- {np.std([r['depth_out'] for r in q]):.2f}, "
              f"T14 {np.mean([r['T14_out'] for r in q]):.2f} +- {np.std([r['T14_out'] for r in q]):.2f} h, dt rms {np.std([r['dt_min'] for r in q]):.1f} min, box depth {np.mean([r['depth_box_out'] for r in q]):.2f} +- {np.std([r['depth_box_out'] for r in q]):.2f}; "
              f"empty-place depth {np.mean([r['depth_no_injection'] for r in q]):+.2f} +- {np.std([r['depth_no_injection'] for r in q]):.2f}")
