"""TIC 398571726 (Gaia DR3 2532597181995835520; SB1, P = 33.6603 +- 0.0126 d, e = 0.049 +- 0.018, omega = 108 +- 28 deg,
K1 = 23.7 km/s; a 4,550 K, 6.8 Rsun giant with a companion of at least 0.56 Msun at M1 = 1.4 Msun): its dips, their
ephemeris, and the companion's missing occultation.
QLP light curves (sectors 3, 30, 42, 43, 97) from MAST's public AWS bucket, cached in ~/.cache/eba-tess; SAP_FLUX on
30-min bins. Each sector is scanned with a box of free centre and duration (8-42 h) on a quadratic baseline over +-3 d
(the fitting of yield/tic195525295_events.py); a dip counts when its background (SAP_BKG) does not move with it. The
clean dips give a linear ephemeris. At the occultation (half a period later, shifted by 2P e cos(omega)/pi, Gaia's
errors drawn) a box of the transit's length is fitted in each covered cycle and stacked, against the same stack at
random phases. Needs numpy, astropy. Run from the repository root; prints to yield/tic398571726-events-output.txt."""
import os, sys, urllib.request, numpy as np
sys.path.insert(0, 'reviews/duet-findings/yield')
import tic195525295_events as E

TIC = 398571726; SECT = {3: 'v01', 30: 'v01', 42: 'v01', 43: 'v01', 97: 'v01'}
PG, PGE, EG, EGE, WG, WGE, TA_G = 33.660264, 0.012642, 0.04880, 0.01828, 108.17, 27.76, 1393.106


def load(s):
    f = f'hlsp_qlp_tess_ffi_s{s:04d}-{TIC:016d}_tess_{SECT[s]}_llc.fits'; p = os.path.join(E.CACHE, f)
    if not os.path.exists(p):
        os.makedirs(E.CACHE, exist_ok=True); urllib.request.urlretrieve(f'{E.B}s{s:04d}/0000/0003/9857/1726/{f}', p)
    E.TIC, E.SECT = TIC, SECT
    return E.load(s)


def scan(L, Ds=np.arange(0.33, 1.76, 0.083)):
    t = L['t']; res = []
    for tc in np.arange(t.min() + 1.5, t.max() - 1.5, 0.5):
        if np.sum(np.abs(t - tc) < 0.5) < 10: continue
        r = E.best(t, L['SAP_FLUX'], tc, half=0.25, Ds=Ds)
        if r: res.append(r)
    res.sort(key=lambda r: -r[2] * np.sign(r[0])); out = []
    for r in res:
        if all(abs(r[5] - x[5]) > 1.5 for x in out):
            sel = np.abs(t - r[5]) < 3
            out.append(r + (E.boxfit(t[sel], L['SAP_BKG'][sel], r[5], r[6])[0],))
        if len(out) >= 3: break
    return out


def main():
    lcs = [load(s) for s in SECT]
    clean = []
    print('three strongest boxes per sector (t, duration, depth, chi2 gain, background change in the box):')
    for L in lcs:
        for r in scan(L):
            ok = abs(r[7]) < 200 and r[0] > 3e-3
            print('  s%-3d t %.3f  %.1f h  %.2f ppt  gain %5.0f  bkg %+7.0f %s' % (L['s'], r[5], r[6] * 24, r[0] * 1e3, r[2], r[7], 'dip' if ok else ''))
            if ok: clean.append((r[5], r[0], r[1], r[6]))
    t = np.array([c[0] for c in clean]); n = np.round((t - t[0]) / PG)
    A = np.vstack([np.ones_like(n), n]).T; c, res, *_ = np.linalg.lstsq(A, t, rcond=None)
    r = t - A @ c; s = max(np.sqrt(np.sum(r ** 2) / max(len(t) - 2, 1)), 0.02); cov = s * s * np.linalg.inv(A.T @ A)   # >= 0.02 d per dip
    print('clean dips at cycles', n.astype(int).tolist(), '; linear ephemeris T0 %.3f, P %.4f +- %.4f d (Gaia %.4f +- %.4f: %+.1f sigma); residuals (h)' % (
        c[0], c[1], np.sqrt(cov[1, 1]), PG, PGE, (c[1] - PG) / PGE), np.round(r * 24, 1).tolist())
    D = np.median([x[3] for x in clean]); dep = np.mean([x[1] for x in clean])
    print('dip depth %.2f ppt (mean), duration %.1f h (median box); Gaia conjunction A predicted at %.3f, the dip at %.3f' % (dep * 1e3, D * 24, TA_G, c[0] + np.round((TA_G - c[0]) / c[1]) * c[1]))
    rng = np.random.default_rng(7)
    sh = [2 * c[1] / np.pi * np.clip(rng.normal(EG, EGE), 0, 1) * np.cos(np.radians(rng.normal(WG, WGE))) for _ in range(4000)]
    for L in lcs:                                   # transits the ephemeris puts inside a sector but no clean dip marks
        for k in range(0, 90):
            tc = c[0] + k * c[1]
            if L['t'].min() < tc < L['t'].max() and all(abs(tc - x[0]) > 0.5 for x in clean):
                near = np.sum(np.abs(L['t'] - tc) < 0.5); print('  predicted transit at %.2f in s%d: %d bins within 12 h' % (tc, L['s'], near))
    print('occultation: half a period after the dip, shifted by %.2f d (16-84%%: %.2f to %.2f)' % (np.median(sh), *np.percentile(sh, [16, 84])))
    import tic195525295_occultation as O
    best = None
    for dsh in np.percentile(sh, [2.5, 16, 50, 84, 97.5]):
        m, e, per = O.stack(lcs, [c[0] + (k + 0.5) * c[1] + dsh for k in range(-5, 90)], D)
        print('  shift %+.2f d: stacked depth %.2f +- %.2f ppt over' % (dsh, m * 1e3, e * 1e3), [(p[0], round(p[2], 2)) for p in per])
    nulls = []
    for _ in range(1500):
        ph = rng.uniform(0, 1)
        if min(abs(((ph + 0.5) % 1 - 0.5) * c[1]), abs(((ph - 0.5 + 0.5) % 1 - 0.5) * c[1])) < 3: continue
        m, e, per = O.stack(lcs, [c[0] + (k + ph) * c[1] for k in range(-5, 90)], D)
        if len(per) >= 2: nulls.append(m * 1e3)
    nulls = np.array(nulls); m0 = O.stack(lcs, [c[0] + (k + 0.5) * c[1] + np.median(sh) for k in range(-5, 90)], D)[0] * 1e3
    print('null (%d random phases with two or more covered cycles): median %.2f, 16-84%% %.2f to %.2f, 2.5-97.5%% %.2f to %.2f ppt; share >= %.2f: %.3f' % (
        len(nulls), np.median(nulls), *np.percentile(nulls, [16, 84, 2.5, 97.5]), m0, np.mean(nulls >= m0)))
    x = 17990.0
    for T2, R2 in ((3000, 0.25), (3400, 0.35), (3800, 0.55), (4200, 0.65)):
        sb = (np.exp(x / 4548) - 1) / (np.exp(x / T2) - 1)
        print('  occultation of a %d K companion whose disc makes the %.1f ppt dip: %.2f ppt' % (T2, dep * 1e3, dep * 1e3 * sb))
    print('  a 0.56 Msun main-sequence star (about 3,800 K, 0.55 Rsun) makes a (0.55/6.8)^2 = %.1f ppt transit' % (1e3 * (0.55 / 6.8) ** 2))


if __name__ == '__main__':
    main()
