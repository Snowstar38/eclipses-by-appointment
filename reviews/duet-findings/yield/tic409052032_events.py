"""TIC 409052032 (Gaia DR3 187075684355571200; SB1, P = 25.5457 +- 0.0114 d, e = 0.077 +- 0.019, omega = 42 +- 12 deg,
K1 = 22.9 km/s; a 4.8 Rsun star with a companion of at least 0.52 Msun at M1 = 1.4 Msun): dips at conjunction A.
QLP SAP_FLUX on 30-min bins (sectors 19, 59, 73, 86) and, as a second reduction of the same pixels, TESS-SPOC PDCSAP
(sectors 59, 73), from MAST's public AWS bucket. The three strongest dips found by yield/conjunction_transits.py give a
linear ephemeris; then a box of free centre (+-0.5 d) and duration (8-30 h) on a quadratic baseline over +-3 d (the
fitting of yield/tic195525295_events.py) is fitted at every transit and occultation that ephemeris puts in a sector,
and the null is the same fit at every whole day at least 3 d from both. Needs numpy, astropy. Run from the repository
root; prints to yield/tic409052032-events-output.txt."""
import os, sys, urllib.request, numpy as np
from astropy.io import fits
sys.path.insert(0, 'reviews/duet-findings/yield')
import tic195525295_events as E

TIC = 409052032; PG, PGE, EC, WG, WGE = 25.545733, 0.011424, 0.07675, 41.636, 12.480; TA_G, SA = 1838.297, 1.369
QLP = {19: 'v01', 59: 'v01', 73: 'v01', 86: 'v01'}; SPOC = [59, 73]
S3 = 'https://stpubdata.s3.amazonaws.com/'; DS = np.arange(8 / 24, 30 / 24 + 1e-9, 1 / 24)


def get(k):
    f = os.path.join(E.CACHE, k.split('/')[-1])
    if not os.path.exists(f):
        os.makedirs(E.CACHE, exist_ok=True); urllib.request.urlretrieve(S3 + k, f)
    return fits.open(f)[1].data


def lc(d, col):
    m = np.isfinite(d['TIME']) & np.isfinite(d[col]) & (d['QUALITY'] == 0)
    t = np.array(d['TIME'][m], float); y = np.array(d[col][m], float); bk = np.array(d['SAP_BKG'][m], float)
    b = np.floor((t - t[0]) / (30 / 1440)).astype(int); nb = np.bincount(b); ok = nb > 0
    t, y, bk = (np.bincount(b, v)[ok] / nb[ok] for v in (t, y, bk))
    return dict(t=t, y=y / np.median(y) - 1, bk=bk - np.median(bk))


def main():
    L = {}
    for s, v in QLP.items():
        L[('qlp', s)] = lc(get(f'mast/hlsp/qlp/s{s:04d}/0000/0004/0905/2032/hlsp_qlp_tess_ffi_s{s:04d}-{TIC:016d}_tess_{v}_llc.fits'), 'SAP_FLUX')
    for s in SPOC:
        L[('spoc', s)] = lc(get(f'mast/hlsp/tess-spoc/s{s:04d}/target/0000/0004/0905/2032/hlsp_tess-spoc_tess_phot_{TIC:016d}-s{s:04d}_tess_v1_lc.fits'), 'PDCSAP_FLUX')
    t3 = np.array([1837.53, 2935.76, 3293.34]); n3 = np.round((t3 - t3[0]) / PG)
    c = np.polyfit(n3, t3, 1); P, T0 = c[0], c[1]
    print('ephemeris from the three dips (cycles %s): T0 %.3f, P %.4f d (Gaia %.4f +- %.4f: %+.1f sigma); Gaia conjunction A at %.3f (sigma %.2f d), the dip at %.3f' % (
        n3.astype(int).tolist(), T0, P, PG, PGE, (P - PG) / PGE, TA_G, SA, T0 + np.round((TA_G - T0) / P) * P))
    rng = np.random.default_rng(11)
    ecw = [np.clip(rng.normal(EC, 0.0193), 0, 1) * np.cos(np.radians(rng.normal(WG, WGE))) for _ in range(4000)]
    shift = 2 * P / np.pi * np.median(ecw)
    print('occultation half a period on, shifted by 2P e cos(omega)/pi = %+.2f d (16-84%%: %+.2f to %+.2f)' % (shift, *(2 * P / np.pi * np.percentile(ecw, [16, 84]))))
    rows = []
    for kind, off in (('transit', 0.0), ('occultation', 0.5 * P + shift)):
        for (prod, s), d in L.items():
            t = d['t']
            for n in range(-5, 90):
                tc = T0 + n * P + off
                if not (t.min() + 0.5 < tc < t.max() - 0.5): continue
                cov = np.sum(np.abs(t - tc) < 0.4)
                r = E.best(t, d['y'], tc, half=0.5 if kind == 'transit' else 0.8, Ds=DS) if cov >= 10 else None
                if r is None:
                    print('  %-11s %-4s s%d  n %d  at %.2f: %d bins within 10 h, not fitted' % (kind, prod, s, n, tc, cov)); continue
                sel = np.abs(t - r[5]) < 3; bk = E.boxfit(t[sel], d['bk'][sel], r[5], r[6])[0]
                rows.append((kind, prod, s, r[0] * 1e3))
                print('  %-11s %-4s s%d  n %d  pred %.3f  fit %.3f (%+.2f d)  %.1f h  %.2f +- %.2f ppt  gain %.0f  bkg %+.0f' % (kind, prod, s, n, tc, r[5], r[5] - tc, r[6] * 24, r[0] * 1e3, r[1] * 1e3, r[2], bk))
    null = []
    for (prod, s), d in L.items():
        if prod != 'qlp': continue
        t = d['t']
        for tc in np.arange(t.min() + 2.5, t.max() - 2.5, 1.0):
            ph = (tc - T0) / P % 1; dA = min(ph, 1 - ph) * P; dB = abs(((tc - T0 - 0.5 * P - shift) / P + 0.5) % 1 - 0.5) * P
            if dA < 3 or dB < 3 or np.sum(np.abs(t - tc) < 1.0) < 30: continue
            r = E.best(t, d['y'], tc, half=0.5, Ds=DS[::2])
            if r:
                sel = np.abs(t - r[5]) < 3
                null.append((r[0] * 1e3, abs(E.boxfit(t[sel], d['bk'][sel], r[5], r[6])[0]) < 200))
    null = np.array(null); q = null[null[:, 1] > 0, 0]
    print('null (QLP): %d boxes, depth 50/90/99%% %.2f / %.2f / %.2f ppt, max %.2f; the %d whose background stays within 200: max %.2f' % (
        len(null), *np.percentile(null[:, 0], [50, 90, 99]), null[:, 0].max(), len(q), q.max()))
    res = t3 - np.polyval(c, n3)
    print('residuals of the three dips about the ephemeris (min):', np.round(res * 1440, 1).tolist())
    for p in ('qlp', 'spoc'):
        v = [r[3] for r in rows if r[0] == 'transit' and r[1] == p and r[3] > 3]
        print('  %s transit depths above 3 ppt: %s' % (p, ', '.join('%.2f' % x for x in v)))


if __name__ == '__main__':
    main()
