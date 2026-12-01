"""Held-out tests of the ground-survey hosts' ephemerides on TESS's 2026 full-frame images (R1826, R1832).
Each star's eclipses are timed on FFI-cube cutouts in every sector tess-point lists up to sector 110, the same way as
timing/r1831_ffi_times.py (15 x 15 pixel cutouts via novelty/tess_cube.py, cached in ~/.cache/eba-tess/cubes; aperture
within 1.5 px of the brightest central pixel; each cadence moved from the CCD's barycentric reference to the star;
a symmetrised template from the star's own 200-s sectors before 2026, fitted with a free shift, depth scale and linear
baseline, smeared over the cadence in the 30- and 10-minute sectors). The ephemeris fitted to the sectors before 2026
predicts the 2026 eclipses. Eclipses: primaries at the house's event period (host-table/ground-sb2-events-output.txt),
and R1826's secondary at its measured phase (0.540).
Needs numpy, scipy, astropy, tess-point. Run from the repository root:
  python3 reviews/duet-findings/timing/ffi_heldout_2026.py > reviews/duet-findings/timing/ffi-heldout-2026-output.txt
Writes timing/ffi-heldout-2026.csv (one row per eclipse).
"""
import sys, numpy as np
from scipy.optimize import least_squares
from astropy.time import Time
from astropy.coordinates import get_body_barycentric
from tess_stars2px import tess_stars2px_function_entry as t2p, tess_stars2px_reverse_function_entry as rev
sys.path.insert(0, 'reviews/duet-findings/novelty')
import tess_cube as C

# id: (TIC, RA, Dec, event period, T0, secondary phase or None)   from host-table/ground-sb2-events-output.txt
STARS = {'R1826': (102982448, 156.147917, -43.248306, 8.922548, 1550.31885, 0.540),
         'R1832': (464342678, 280.466417, -62.800833, 14.527846, 1658.39081, None)}
FIRST_2026 = 99      # sector 99 began in January 2026


def unit(ra, dec):
    a, d = np.radians(ra), np.radians(dec)
    return np.array([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)])


def phot(d):
    f = d['flux']; med = np.nanmedian(f, axis=2)
    j, i = np.unravel_index(np.nanargmax(med[6:9, 6:9]), (3, 3)); j += 6; i += 6
    yy, xx = np.mgrid[:15, :15]; r = np.hypot(yy - j, xx - i)
    ap = (r <= 1.5) & (med > 0.15 * med[j, i])
    bkg = np.nanmedian(f[(r >= 4) & (med < np.percentile(med, 50))], axis=0)
    fl = np.nansum(f[ap] - bkg, axis=0); t = (d['TSTART'] + d['TSTOP']) / 2
    ok = (d['DQUALITY'] == 0) & np.isfinite(fl) & (fl > 0) & np.isfinite(t)
    return t[ok], fl[ok] / np.median(fl[ok]) - 1


def load(tic, ra, dec):
    o = t2p(tic, ra, dec); D = {}
    for s, cam, ccd, col, row in zip(o[3], o[4], o[5], o[6], o[7]):
        s, cam, ccd = int(s), int(cam), int(ccd)
        if s > 110: continue
        if min(row, col) < 9 or max(row, col) > 2040:
            print(f'   s{s}: the star is at pixel ({col:.0f}, {row:.0f}), too near the CCD edge for a cutout'); continue
        try:
            d = C.cached_cutout(s, cam, ccd, int(round(row)) - 8, int(round(col)) - 8, 15, f'tic{tic}')
        except Exception as x:
            print(f'   s{s}: no cube ({x})'); continue
        t, y = phot(d)
        r = rev(s, cam, ccd, float(d['BTC_PIX1'][0]), float(d['BTC_PIX2'][0]))
        pos = get_body_barycentric('earth', Time(t + 2457000.0, format='jd', scale='tdb'))
        xyz = np.vstack([pos.x.to('au').value, pos.y.to('au').value, pos.z.to('au').value]).T
        dt = xyz @ (unit(ra, dec) - unit(r[0], r[1])) * 499.004784 / 86400.0
        D[s] = (t + dt, y, np.median(np.diff(t)) * 1440)
        print(f'   s{s:3d} camera {cam} CCD {ccd}: {len(t)} cadences of {D[s][2]:.1f} min, {t.min():.2f}-{t.max():.2f}, '
              f'barycentric shift {np.median(dt)*86400:+.1f} s, scatter {np.std(y)*1e3:.1f} ppt')
    return D


def template(D, T0, P, secs, half=0.25):
    x, y = [], []
    for s in secs:
        t, f = D[s][0], D[s][1]; ph = ((t - T0) / P + 0.5) % 1 - 0.5; m = np.abs(ph * P) < half
        x.append(ph[m] * P); y.append(f[m])
    x = np.concatenate(x); y = np.concatenate(y); xs = np.concatenate([x, -x]); ys = np.concatenate([y, y])
    g = np.arange(-half, half + 1e-9, 2 / 1440)
    tm = np.array([np.median(ys[np.abs(xs - c) < 4 / 1440]) for c in g])
    return g, tm - np.median(tm[np.abs(g) > 0.18])


def model(tt, p, g, tm, cad):
    k = np.linspace(-0.5, 0.5, 9) * cad / 1440 if cad > 5 else np.zeros(1)
    return p[2] + p[3] * (tt - p[0]) + p[1] * np.mean([np.interp(tt - p[0] + kk, g, tm, left=0, right=0) for kk in k], axis=0)


def time_events(D, T0, P, g, tm, win=0.4):
    rows = []
    for s, (t, f, cad) in D.items():
        for n in range(int(np.ceil((t.min() - T0) / P)) - 1, int(np.floor((t.max() - T0) / P)) + 2):
            tc = T0 + n * P; m = np.abs(t - tc) < win
            if m.sum() < 0.6 * 2 * win * 1440 / cad or np.sum(np.abs(t[m] - tc) < 0.06) < 0.6 * 0.12 * 1440 / cad: continue
            if np.sum(t[m] < tc - 0.15) < 3 or np.sum(t[m] > tc + 0.15) < 3: continue
            tt, yy = t[m], f[m]
            r = least_squares(lambda p: yy - model(tt, p, g, tm, cad), [tc, 1.0, 0, 0])
            s2 = np.sum(r.fun ** 2) / (len(yy) - 4); cov = np.linalg.inv(r.jac.T @ r.jac) * s2
            if r.x[1] < 0.3: continue
            rows.append((s, n, r.x[0], np.sqrt(cov[0, 0]), r.x[1], len(yy)))
    return np.array(rows)


def lin(E):
    w = 1 / E[:, 3] ** 2; A = np.vstack([np.ones(len(E)), E[:, 1]]).T
    Cv = np.linalg.inv(A.T @ (A * w[:, None])); c = Cv @ (A.T @ (w * E[:, 2]))
    chi = np.sum(w * (E[:, 2] - A @ c) ** 2)
    return c, Cv * max(1, chi / max(len(E) - 2, 1)), chi


def main():
    out = open('reviews/duet-findings/timing/ffi-heldout-2026.csv', 'w')
    out.write('review_id,kind,sector,cycle,t_mid_btjd,err_min,depth_scale,n_points\n')
    for rid, (tic, ra, dec, P, T0, phs) in STARS.items():
        print(f'\n{rid} (TIC {tic}), event period {P} d, T0 {T0}')
        D = load(tic, ra, dec)
        secs = [s for s in D if s < FIRST_2026 and D[s][2] < 5]
        kinds = [('primary', 0.0)] + ([('secondary', phs)] if phs else [])
        res = {}
        for lab, off in kinds:
            t0, PP = T0 + off * P, P
            for _ in range(3):
                g, tm = template(D, t0, PP, secs); E = time_events(D, t0, PP, g, tm)
                fit = E[E[:, 0] < FIRST_2026]
                if len(fit) >= 2:
                    c, _, _ = lin(fit); t0 = c[0]
                    if lab == 'primary' and len(np.unique(fit[:, 0])) > 1: PP = c[1]
            res[lab] = E
            for r in E:
                out.write(f'{rid},{lab},{int(r[0])},{r[1]+off:.3f},{r[2]:.6f},{r[3]*1440:.3f},{r[4]:.4f},{int(r[5])}\n')
            print(f'   {lab}: template depth {-tm.min()*1e3:.0f} ppt (sectors {secs}); {len(E)} eclipses timed, {np.sum(E[:,0] >= FIRST_2026)} in 2026')
        Ep = res['primary']; fit = Ep[Ep[:, 0] < FIRST_2026]
        (a, b), cov, chi = lin(fit)
        print(f'   primary ephemeris before 2026: T0 {a:.6f}, P {b:.7f} +- {np.sqrt(cov[1,1]):.7f} d; chi2 {chi:.1f} for {len(fit)-2}')
        for s in np.unique(Ep[:, 0]):
            m = Ep[:, 0] == s; n = Ep[m, 1]
            oc = (Ep[m, 2] - (a + b * n)) * 1440; w = 1 / (Ep[m, 3] * 1440) ** 2
            pe = np.sqrt(cov[0, 0] + n.mean() ** 2 * cov[1, 1] + 2 * n.mean() * cov[0, 1]) * 1440
            yr = Time(np.mean(Ep[m, 2]) + 2457000, format='jd').decimalyear
            tag = 'held out' if s >= FIRST_2026 else ''
            print(f'     s{int(s):3d} ({yr:.1f}) primaries {m.sum():2d}: O-C {np.sum(oc*w)/w.sum():+6.2f} +- {w.sum()**-0.5:.2f} min '
                  f'(ephemeris error {pe:.2f}); depth scale {np.mean(Ep[m,4]):.3f} {tag}')
        if 'secondary' in res and len(res['secondary']):
            Es = res['secondary']
            for s in np.unique(Es[:, 0]):
                m = Es[:, 0] == s; ph = ((Es[m, 2] - a) / b) % 1; w = 1 / (Es[m, 3] / b) ** 2
                print(f'     s{int(s):3d} secondaries {m.sum():2d}: phase {np.sum(ph*w)/w.sum():.5f} +- {w.sum()**-0.5:.5f}, depth scale {np.mean(Es[m,4]):.3f}')
            pre = Es[:, 0] < FIRST_2026; post = ~pre
            if pre.sum() and post.sum():
                ph = ((Es[:, 2] - a) / b) % 1; w = 1 / (Es[:, 3] / b) ** 2
                p1 = np.sum(ph[pre] * w[pre]) / w[pre].sum(); p2 = np.sum(ph[post] * w[post]) / w[post].sum()
                e1 = w[pre].sum() ** -0.5; e2 = w[post].sum() ** -0.5
                print(f'   secondary phase before 2026 {p1:.5f} +- {e1:.5f}, in 2026 {p2:.5f} +- {e2:.5f}: change {(p2-p1)*b*1440:+.2f} +- {np.hypot(e1,e2)*b*1440:.2f} min')
    out.close()


if __name__ == '__main__':
    main()
