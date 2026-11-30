"""TOI-2008.01 (TIC 70887357) in the 2026 TESS sectors 106, 108 and 109, which have no QLP or TESS-SPOC light curve
yet: aperture photometry on 15 x 15 pixel cutouts read by byte range from the FFI cubes on MAST's public AWS bucket
(`tess_cube.py`; pixel positions from tess-point), cached in ~/.cache/eba-tess/cubes. The aperture is every pixel
within 2.6 px of the star's peak and above 5% of it; the background is the median of the pixels 5 px and more from
the peak, per cadence; times are the cadence mid-times (BTJD, barycentred for the CCD); cadences with DQUALITY 0.

The ephemeris tested is the one the 2019 and 2021 dips give on their own (`toi_window_fates.py`: 1454.3375 +
14-cycle period 51.7023 d) against Gaia's SB1 conjunction B (whose nominal period puts 2026's events 5.7-5.8 d
earlier). The s106 event is fitted with the same trapezoid as the 2019-21 dips; s108 starts after a data gap inside
the predicted event, so its egress is fitted with the s106 shape and only the centre free; at conjunction A (24.69 +-
0.33 d after B by Gaia's covariance) in s109 a box of the occultation's duration measures the depth.
Needs numpy, scipy, tess-point. Run from the repository root:
  python3 reviews/duet-findings/novelty/toi2008_ffi.py > reviews/duet-findings/novelty/toi2008-ffi-output.txt
"""
import sys, numpy as np
from scipy.optimize import curve_fit
sys.path.insert(0, 'reviews/duet-findings/novelty')
import tess_cube as C
from toi_window_fates import trap, fit_dip

RA, DEC = 63.85763884734929, -16.90214865433732
T0, P14 = 1454.3375, 51.7023            # 2019-21 dips (toi-window-fates-output.txt)
GB, PG = 1452.611, 51.62784              # Gaia SB1 nominal conjunction B (cycle 20) and period
AB = 24.692; eAB = 0.329                 # conjunction A after B, Gaia covariance (toi_window_fates.py draws)
OLD = [(1454.3375, 0.0053, 'QLP/TESS-SPOC s5'), (2178.1693, 0.0011, 'QLP/TESS-SPOC s32')]  # s5 error: half the QLP-TESS-SPOC difference


def positions():
    from tess_stars2px import tess_stars2px_function_entry as t2p
    r = t2p(1, RA, DEC)
    return [(int(s), int(c), int(d), float(x), float(y)) for s, c, d, x, y in zip(r[3], r[4], r[5], r[6], r[7]) if s >= 100]


def phot(d):
    f = d['flux']; med = np.nanmedian(f, axis=2)
    j, i = np.unravel_index(np.nanargmax(med[4:11, 4:11]), (7, 7)); j += 4; i += 4
    yy, xx = np.mgrid[:15, :15]; r = np.hypot(yy - j, xx - i)
    ap = (r <= 2.6) & (med > 0.05 * med[j, i]); bk = r >= 5
    bkg = np.nanmedian(f[bk], axis=0); fl = np.nansum(f[ap] - bkg, axis=0)
    t = (d['TSTART'] + d['TSTOP']) / 2; ok = (d['DQUALITY'] == 0) & np.isfinite(fl) & (fl > 0)
    return t[ok], fl[ok] / np.median(fl[ok]) - 1, int(ap.sum()), (j, i)


def main():
    lcs = {}
    for s, cam, ccd, col, row in positions():
        d = C.cached_cutout(s, cam, ccd, int(round(row)) - 8, int(round(col)) - 8, 15, 'tic70887357')
        t, y, nap, pk = phot(d); lcs[s] = (t, y)
        print(f's{s} camera {cam} CCD {ccd} (col {col:.0f}, row {row:.0f}): {len(t)} cadences {t.min():.2f}-{t.max():.2f}, aperture {nap} px, peak at cutout {pk}, '
              f'200-s rms {np.std(y)*1e3:.2f} ppt')
    print()
    # predictions, each printed with how much data lies within 1 d
    print('Predictions inside the 2026 sectors:')
    for s, (t, y) in lcs.items():
        for n in range(50, 60):
            for lab, tc in (('B, 2019-21 ephemeris', T0 + n * P14), ('B, Gaia nominal', GB + n * PG),
                            ('A, 2019-21 ephemeris', T0 + n * P14 + AB), ('A, Gaia nominal', GB + n * PG + AB)):
                if t.min() - 0.3 < tc < t.max() + 0.3:
                    print(f'   s{s} cycle {n}: {lab:22s} {tc:9.3f}  cadences within 0.5 d {np.sum(np.abs(t - tc) < 0.5):4d}')
    print()
    ev = list(OLD)
    t, y = lcs[106]
    p, e, rms, n = fit_dip(t, y, T0 + 54 * P14)
    print(f's106 event: T_mid {p[0]:.4f} +- {e:.4f}  depth {p[1]*1e3:.2f} ppt  total {p[2]*24:.2f} h  ingress {p[3]*24:.2f} h  rms {rms*1e3:.2f} ppt (n {n})')
    print(f'   observed - predicted: 2019-21 ephemeris {(p[0] - (T0 + 54 * P14))*24*60:+.1f} min; Gaia nominal conjunction B {p[0] - (GB + 54 * PG):+.2f} d')
    ev.append((p[0], e, 'FFI s106'))
    shape = p
    t, y = lcs[108]; tc = T0 + 55 * P14; m = np.abs(t - tc) < 1.2
    f = lambda tt, c, c0, c1, c2: trap(tt, c, shape[1], shape[2], shape[3], c0, c1, c2)
    q, Q = curve_fit(f, t[m], y[m], p0=[tc, 0, 0, 0])
    r = y[m] - f(t[m], *q); s2 = np.std(r)
    first = t[m][t[m] > tc - 0.5].min()
    print(f's108 event: data resume at {first:.3f}, {(first - q[0])*24:+.2f} h from the fitted centre {q[0]:.4f} +- {np.sqrt(Q[0,0]):.4f} '
          f'(egress only, s106 shape fixed; rms {s2*1e3:.2f} ppt); observed - predicted {(q[0] - tc)*24*60:+.1f} min')
    # conjunction A in s109
    t, y = lcs[109]; ta = T0 + 55 * P14 + AB; D = shape[2]
    res = []
    for c in np.arange(ta - 3 * eAB, ta + 3 * eAB + 1e-9, 0.01):
        inn = np.abs(t - c) < D / 2; out = (np.abs(t - c) >= D / 2) & (np.abs(t - c) < D / 2 + 0.5)
        if inn.sum() > 50 and out.sum() > 50:
            res.append((c, np.mean(y[out]) - np.mean(y[inn]), np.std(y[inn]) / np.sqrt(inn.sum())))
    res = np.array(res)
    k = np.argmax(res[:, 1])
    cover = np.mean([np.sum(np.abs(t - c) < 0.02) > 3 for c in np.arange(ta - 3 * eAB, ta + 3 * eAB, 0.02)])
    print(f's109 conjunction A predicted {ta:.3f} +- {eAB:.2f} d: data cover {cover*100:.0f}% of +-3 sigma; box ({D*24:.1f} h) depths {res[:,1].min()*1e3:+.2f} to {res[:,1].max()*1e3:+.2f} ppt '
          f'(largest at {res[k,0]:.2f}, white-noise error {res[k,2]*1e3:.2f} ppt)')
    # ephemeris from all full events
    tt = np.array([x[0] for x in ev]); ee = np.array([x[1] for x in ev]); nn = np.round((tt - T0) / P14)
    A = np.vstack([np.ones_like(nn), nn]).T / ee[:, None]; c, *_ = np.linalg.lstsq(A, tt / ee, rcond=None)
    cov = np.linalg.inv(A.T @ A); chi = np.sum(((tt - (c[0] + c[1] * nn)) / ee) ** 2)
    print()
    print(f'Linear ephemeris from {len(tt)} events (cycles {", ".join(str(int(x)) for x in nn)}): T0 {c[0]:.4f} +- {np.sqrt(cov[0,0]):.4f}, P {c[1]:.5f} +- {np.sqrt(cov[1,1]):.5f} d, chi2 {chi:.1f} for {len(tt)-2}')
    sc = max(1, np.sqrt(chi / max(len(tt) - 2, 1)))
    print(f'   P with errors scaled by sqrt(chi2/dof): +- {np.sqrt(cov[1,1])*sc:.5f} d; against Gaia SB1 51.62784 +- 0.03940: {(c[1]-51.62784)/0.03940:+.2f} sigma; '
          f'against Gaia astrometric 51.564 +- 0.099: {(c[1]-51.5645)/0.0994:+.2f} sigma')
    sys.path.insert(0, 'reviews/duet-findings/gaia-errors'); import window_covariance as W
    from toi_window_fates import gaia
    v, err, Cg = W.orbit(gaia()[0])
    tg = W.t_at(v, 1, 0); m = np.round((tg - c[0]) / c[1]); te = c[0] + m * c[1]; sf, _ = W.sigmas(v, err, Cg, 1, 0)
    print(f'   at Gaia\'s reference epoch (2016.0) the ephemeris is {te - tg:+.3f} d from Gaia\'s conjunction B {tg:.3f} (sigma {sf:.3f}, {(te - tg)/sf:+.2f})')
    print(f'   s108 egress-only centre against it: {(q[0] - (c[0] + c[1] * 55))*24*60:+.1f} min')
    for n in range(56, 66):
        tb = c[0] + c[1] * n
        if 4345 < tb < 4900:
            print(f'   next occultations (conjunction B): cycle {n} BTJD {tb:.3f} +- {np.sqrt(cov[0,0] + n*n*cov[1,1] + 2*n*cov[0,1])*sc*24*60:.1f} min')


if __name__ == '__main__':
    main()
