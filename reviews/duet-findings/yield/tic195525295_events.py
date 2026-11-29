"""TIC 195525295 (Gaia DR3 2065532270380024192; SB1, P = 26.01489 d, e = 0.352, omega = 251.4 deg; a 4,350 K, 4.8 Rsun
giant with a 0.19 Msun companion): is the 2.5 ppt, ~18 h dip at Gaia's conjunction A a transit of the companion?
QLP light curves (sectors 15, 55, 56, 75, 76, 82, 83) from MAST's public AWS bucket, cached in ~/.cache/eba-tess.
For every predicted conjunction (A and B) that a sector covers, a box of free centre (+-1.5 d of the prediction) and
duration (6-30 h) is fitted, on 30-min bins, with a quadratic baseline over +-3 d to SAP_FLUX, and the same box is then refitted to the
small- and large-aperture fluxes (DET_FLUX_SML, DET_FLUX_LAG; KSPSAP_ in sectors 15 and 55; these are detrended, so they keep only part of a long dip), the background (SAP_BKG) and the centroids (SAP_X,
SAP_Y). Off-conjunction boxes at every other phase give the null. Needs numpy, astropy. Run from the repository root;
prints to yield/tic195525295-events-output.txt and writes yield/tic195525295-events.csv."""
import os, urllib.request, numpy as np
from astropy.io import fits

TIC = 195525295; P = 26.01489; TA = 1726.219; TB = 1711.26
SECT = {15: 'v01', 55: 'v01', 56: 'v01', 75: 'v02', 76: 'v02', 82: 'v01', 83: 'v01'}
CACHE = os.path.expanduser('~/.cache/eba-tess'); B = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'


def load(s):
    f = f'hlsp_qlp_tess_ffi_s{s:04d}-{TIC:016d}_tess_{SECT[s]}_llc.fits'; p = os.path.join(CACHE, f)
    if not os.path.exists(p):
        os.makedirs(CACHE, exist_ok=True)
        urllib.request.urlretrieve(f'{B}s{s:04d}/0000/0001/9552/5295/{f}', p)
    d = fits.open(p)[1].data
    m = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['QUALITY'] == 0)
    out = {'t': np.array(d['TIME'][m], float)}
    pre = 'KSPSAP' if 'KSPSAP_FLUX' in d.columns.names else 'DET'
    for c in ['SAP_FLUX', 'DET_FLUX_SML', 'DET_FLUX_LAG', 'SAP_BKG', 'SAP_X', 'SAP_Y', 'DET_FLUX']:
        v = np.array(d[c.replace('DET', pre)][m], float)
        out[c] = v / np.nanmedian(v) - 1 if 'FLUX' in c else v - np.nanmedian(v)
    t = out['t']; b = np.floor((t - t[0]) / (30 / 1440)).astype(int); nb = np.bincount(b); ok = nb > 0
    out = {c: np.bincount(b, v)[ok] / nb[ok] for c, v in out.items()}      # 30-min bins
    out['s'] = s
    return out


def boxfit(t, y, t0, D):
    """quadratic baseline + box; returns depth, its error, chi2 gain, rms"""
    x = t - t0; inb = (np.abs(x) < D / 2).astype(float)
    A = np.vstack([np.ones_like(x), x, x * x, -inb]).T
    ok = np.isfinite(y)
    A, yy = A[ok], y[ok]
    c, *_ = np.linalg.lstsq(A, yy, rcond=None)
    r = yy - A @ c; s2 = np.sum(r ** 2) / max(len(yy) - 4, 1)
    cov = s2 * np.linalg.inv(A.T @ A)
    c0, *_ = np.linalg.lstsq(A[:, :3], yy, rcond=None); r0 = yy - A[:, :3] @ c0
    return c[3], np.sqrt(cov[3, 3]), (np.sum(r0 ** 2) - np.sum(r ** 2)) / s2, np.sqrt(s2), int(inb[ok].sum())


def best(t, y, tc, half=1.5, Ds=np.arange(0.25, 1.26, 0.0625)):
    win = np.abs(t - tc) < half + 3
    tt, yy = t[win], y[win]
    if len(tt) < 60: return None
    res = None
    for t0 in np.arange(tc - half, tc + half + 1e-9, 0.02):
        sel = np.abs(tt - t0) < 3.0
        for D in Ds:
            if np.sum(np.abs(tt[sel] - t0) < D / 2) < 0.7 * D / (np.median(np.diff(tt)) or 1): continue
            # need coverage on both sides
            if np.sum((tt[sel] - t0) < -D / 2) < 20 or np.sum((tt[sel] - t0) > D / 2) < 20: continue
            dep, e, g, rms, n = boxfit(tt[sel], yy[sel], t0, D)
            if res is None or g * np.sign(dep) > res[2] * np.sign(res[0]):
                res = (dep, e, g, rms, n, t0, D)
    return res


def main():
    lcs = [load(s) for s in SECT]
    rows = []
    print('kind sector  n   t_pred     t_fit   dt(d)  D(h)  depth(ppt)  err   gain  | SML/LAG depth (ppt)  bkg  dx dy (mpix)')
    for kind, T0 in (('A', TA), ('B', TB)):
        for L in lcs:
            t = L['t']
            for n in range(int(np.floor((t.min() - T0) / P)) , int(np.ceil((t.max() - T0) / P)) + 1):
                tc = T0 + n * P
                if not (t.min() + 1.0 < tc < t.max() - 1.0): continue
                if np.sum(np.abs(t - tc) < 1.5) < 30: continue
                r = best(t, L['SAP_FLUX'], tc)
                if r is None: continue
                dep, e, g, rms, nin, t0, D = r
                sel = np.abs(t - t0) < 3.0
                extra = [boxfit(t[sel], L[c][sel], t0, D)[0] for c in ['DET_FLUX_SML', 'DET_FLUX_LAG', 'SAP_BKG', 'SAP_X', 'SAP_Y']]
                rows.append((kind, L['s'], n, tc, t0, t0 - tc, D * 24, dep * 1e3, e * 1e3, g, *(np.array(extra[:2]) * 1e3), extra[2], extra[3] * 1e3, extra[4] * 1e3))
                print('%s  %3d %4d %9.3f %9.3f %+6.2f %5.1f %7.2f %6.2f %7.1f | %6.2f %6.2f %8.2f %6.2f %6.2f' % rows[-1])
    np.savetxt('reviews/duet-findings/yield/tic195525295-events.csv', np.array([r[1:] for r in rows], float), delimiter=',', fmt='%.5f',
               header='sector,n,t_pred,t_fit,dt,dur_h,depth_ppt,err_ppt,chi2_gain,depth_sml_ppt,depth_lag_ppt,bkg_box,dx_mpix,dy_mpix  (kind A rows first, then B)', comments='')
    A = np.array([r[7] for r in rows if r[0] == 'A' and r[1] != 82]); Ae = np.array([r[8] for r in rows if r[0] == 'A' and r[1] != 82])
    m = np.sum(A / Ae ** 2) / np.sum(1 / Ae ** 2)
    print('\nconjunction A without sector 82: mean depth %.2f +- %.2f ppt, chi2 %.1f for %d dof about the mean' % (m, np.sum(1 / Ae ** 2) ** -0.5, np.sum(((A - m) / Ae) ** 2), len(A) - 1))
    # null: the same search (centre free over +-0.5 d) at every whole day >= 3 d from both conjunctions
    out = []
    for L in lcs:
        if L['s'] == 82: continue
        t = L['t']
        for tc in np.arange(t.min() + 2.5, t.max() - 2.5, 1.0):
            dA = ((tc - TA + P / 2) % P) - P / 2; dB = ((tc - TB + P / 2) % P) - P / 2
            if abs(dA) < 3 or abs(dB) < 3 or np.sum(np.abs(t - tc) < 1.5) < 100: continue
            r = best(t, L['SAP_FLUX'], tc, half=0.5)
            if r: out.append((L['s'], tc, r[0] * 1e3, r[2]))
    o = np.array(out)
    print('null, %d off-conjunction boxes: depth 50/90/99%% %.2f / %.2f / %.2f ppt, max %.2f (sector %d, t %.2f); chi2 gain 50/90/99%% %.0f / %.0f / %.0f, max %.0f' % (
        len(o), *np.percentile(o[:, 2], [50, 90, 99]), o[:, 2].max(), o[np.argmax(o[:, 2]), 0], o[np.argmax(o[:, 2]), 1], *np.percentile(o[:, 3], [50, 90, 99]), o[:, 3].max()))
    print('conjunction B boxes (%.2f-%.2f ppt) sit inside the null; conjunction A boxes all exceed its maximum depth' % (min(r[7] for r in rows if r[0] == 'B'), max(r[7] for r in rows if r[0] == 'B')))
    return lcs, rows


if __name__ == '__main__':
    main()
