"""R596 (TIC 18558131; Gaia SB1, P = 5.3397 d, e = 0.04): its eclipse times in every TESS sector from 2018 to 2026,
measured the same way on the FFI cubes, with primaries and secondaries timed separately.

Light curves: 15 x 15 pixel cutouts read by byte range from the FFI cubes on MAST's public AWS bucket
(`novelty/tess_cube.py`; sectors from tess-point: 8, 35, 62, 89, 99, 109, 110), cached in ~/.cache/eba-tess/cubes.
R596 (G 12.5) has brighter neighbours 3-5 px away, so the aperture is the pixels within 1.5 px of the brightest of the
central 3 x 3 and above 15% of it; the background is the per-cadence median of the fainter half of the pixels 4 px and
more away. Times are cadence mid-times; the cubes are barycentred for the CCD's reference pixel (BTC_PIX1/2, placed on
the sky with tess-point), so each time gets the difference between the target's and the reference's Roemer delay
(Earth's barycentric position for the spacecraft's; -31 to +36 s). Eclipses: a template made from sectors 62 and 89,
folded and symmetrised about its own centre (iterated with the ephemeris), fitted to each eclipse whose core and both
sides are covered (+-0.35 d window) with a free shift, depth scale and linear baseline, smeared over the cadence in
sectors 8 and 35; errors from the fit covariance scaled by the residual rms. Secondaries the same way at phase 0.5.
Needs numpy, scipy, astropy, tess-point. Run from the repository root:
  python3 reviews/duet-findings/timing/r596_ffi_times.py > reviews/duet-findings/timing/r596-ffi-times-output.txt
Writes timing/r596-ffi-times.csv (one row per eclipse).
"""
import sys, numpy as np
from scipy.optimize import least_squares
from astropy.time import Time
from astropy.coordinates import get_body_barycentric
from tess_stars2px import tess_stars2px_function_entry as t2p, tess_stars2px_reverse_function_entry as rev
sys.path.insert(0, 'reviews/duet-findings/novelty')
import tess_cube as C

RA, DEC = 137.633603927097, -30.4807450004206
TAG = 'tic18558131'
QLP = [(8, 1525.867449, 0.0002431), (62, 2994.2014688, 0.0002035), (62, 2999.5407281, 0.0002191),
       (62, 3004.8801545, 0.0002156), (62, 3010.2194007, 0.0001995), (99, 4067.4164716, 0.0004439)]   # timing/etv-events.csv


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


def load():
    o = t2p(1, RA, DEC); D = {}
    for s, cam, ccd, col, row in zip(o[3], o[4], o[5], o[6], o[7]):
        s, cam, ccd = int(s), int(cam), int(ccd)
        if s > 110: continue
        d = C.cached_cutout(s, cam, ccd, int(round(row)) - 8, int(round(col)) - 8, 15, TAG)
        t, y = phot(d)
        r = rev(s, cam, ccd, float(d['BTC_PIX1'][0]), float(d['BTC_PIX2'][0]))
        pos = get_body_barycentric('earth', Time(t + 2457000.0, format='jd', scale='tdb'))
        xyz = np.vstack([pos.x.to('au').value, pos.y.to('au').value, pos.z.to('au').value]).T
        dt = xyz @ (unit(RA, DEC) - unit(r[0], r[1])) * 499.004784 / 86400.0
        D[s] = (t + dt, y, np.median(np.diff(t)) * 1440)
        print(f's{s:3d} camera {cam} CCD {ccd}: {len(t)} cadences of {D[s][2]:.1f} min, {t.min():.2f}-{t.max():.2f}; reference pixel at RA {r[0]:.2f} Dec {r[1]:.2f}, '
              f'barycentric shift {np.median(dt)*86400:+.1f} s')
    return D


def template(D, T0, P, secs=(62, 89), half=0.2):
    x, y = [], []
    for s in secs:
        t, f = D[s][0], D[s][1]; ph = ((t - T0) / P + 0.5) % 1 - 0.5; m = np.abs(ph * P) < half
        x.append(ph[m] * P); y.append(f[m])
    x = np.concatenate(x); y = np.concatenate(y); xs = np.concatenate([x, -x]); ys = np.concatenate([y, y])
    g = np.arange(-half, half + 1e-9, 2 / 1440)
    tm = np.array([np.median(ys[np.abs(xs - c) < 3 / 1440]) for c in g])
    return g, tm - np.median(tm[np.abs(g) > 0.15])


def model(tt, p, g, tm, cad):
    k = np.linspace(-0.5, 0.5, 9) * cad / 1440 if cad > 5 else np.zeros(1)
    return p[2] + p[3] * (tt - p[0]) + p[1] * np.mean([np.interp(tt - p[0] + kk, g, tm, left=0, right=0) for kk in k], axis=0)


def time_events(D, T0, P, g, tm, win=0.35):
    rows = []
    for s, (t, f, cad) in D.items():
        for n in range(int(np.ceil((t.min() - T0) / P)) - 1, int(np.floor((t.max() - T0) / P)) + 2):
            tc = T0 + n * P; m = np.abs(t - tc) < win
            if m.sum() < 0.6 * 2 * win * 1440 / cad or np.sum(np.abs(t[m] - tc) < 0.06) < 0.6 * 0.12 * 1440 / cad: continue
            if np.sum(t[m] < tc - 0.12) < 3 or np.sum(t[m] > tc + 0.12) < 3: continue
            tt, yy = t[m], f[m]
            r = least_squares(lambda p: yy - model(tt, p, g, tm, cad), [tc, 1.0, 0, 0])
            s2 = np.sum(r.fun ** 2) / (len(yy) - 4); cov = np.linalg.inv(r.jac.T @ r.jac) * s2
            rows.append((s, n, r.x[0], np.sqrt(cov[0, 0]), r.x[1], len(yy)))
    return np.array(rows)


def solve(E):
    w = 1 / E[:, 3] ** 2; A = np.vstack([np.ones(len(E)), E[:, 1]]).T
    return np.linalg.solve(A.T @ (A * w[:, None]), A.T @ (w * E[:, 2]))


def poly(t, n, e, deg):
    x = (n - 300) / 300
    A = np.vstack([x ** k for k in range(deg + 1)]).T / e[:, None]
    c, *_ = np.linalg.lstsq(A, t / e, rcond=None); chi = np.sum((t / e - A @ c) ** 2)
    return chi, c, np.linalg.inv(A.T @ A)


def main():
    D = load()
    T0, P = 1525.868, 5.3393858
    out = {}
    for lab, off in (('primary', 0.0), ('secondary', 0.5)):
        t0 = T0 + off * P
        for _ in range(3):
            g, tm = template(D, t0, P); E = time_events(D, t0, P, g, tm); t0, Pk = solve(E)
            if lab == 'primary': P = Pk
        out[lab] = E
        print(f'{lab}: template depth {-tm.min()*1e3:.0f} ppt, {len(E)} eclipses timed')
    Ep, Es = out['primary'], out['secondary']
    T0, P = solve(Ep)
    print(f'\nprimary linear ephemeris: T0 {T0:.6f}, P {P:.7f} d')
    with open('reviews/duet-findings/timing/r596-ffi-times.csv', 'w') as f:
        f.write('kind,sector,cycle,t_mid_btjd,err_min,depth_scale,n_points\n')
        for lab, E, o in (('primary', Ep, 0), ('secondary', Es, 0.5)):
            for r in E:
                f.write(f'{lab},{int(r[0])},{r[1]+o:.1f},{r[2]:.6f},{r[3]*1440:.3f},{r[4]:.4f},{int(r[5])}\n')
    print('\nFFI against the house QLP times for the same eclipses (timing/etv-events.csv):')
    for s, tq, eq in QLP:
        i = np.argmin(np.abs(Ep[:, 2] - tq))
        if abs(Ep[i, 2] - tq) < 0.05:
            print(f'   s{s:3d} {tq:.4f}: FFI - QLP {(Ep[i,2]-tq)*1440:+.2f} +- {np.hypot(eq, Ep[i,3])*1440:.2f} min')
        else:
            t = D[s][0]; gap = [(t[k], t[k + 1]) for k in np.where(np.diff(t) > 0.1)[0] if t[k] < tq < t[k + 1] + 0.2]
            print(f'   s{s:3d} {tq:.4f}: not timed here (its core or one side is uncovered; FFI data gap {gap[0][0]:.2f}-{gap[0][1]:.2f})' if gap else f'   s{s:3d} {tq:.4f}: not timed here')
    ocp = (Ep[:, 2] - (T0 + P * Ep[:, 1])) * 1440
    ocs = (Es[:, 2] - (T0 + P * (Es[:, 1] + 0.5))) * 1440; ws = 1 / (Es[:, 3] * 1440) ** 2; so = np.sum(ocs * ws) / ws.sum(); ocs -= so
    print(f'\nsector means of O - C (min) against the primary ephemeris; secondaries less their mean offset ({so:+.2f} min from phase 0.5):')
    for s in np.unique(Ep[:, 0]):
        mp = Ep[:, 0] == s; ms = Es[:, 0] == s; wp = 1 / (Ep[mp, 3] * 1440) ** 2; wq = 1 / (Es[ms, 3] * 1440) ** 2
        yr = Time(np.mean(Ep[mp, 2]) + 2457000, format='jd').decimalyear
        print(f'   s{int(s):3d} ({yr:.1f})  primaries {mp.sum()}: {np.sum(ocp[mp]*wp)/wp.sum():+6.2f} +- {wp.sum()**-0.5:.2f}   '
              f'secondaries {ms.sum()}: {np.sum(ocs[ms]*wq)/wq.sum():+6.2f} +- {wq.sum()**-0.5:.2f}')
    print('\nfits (x = (cycle - 300)/300):')
    for lab, t, n, e in (('primaries', Ep[:, 2], Ep[:, 1], Ep[:, 3]), ('secondaries', Es[:, 2], Es[:, 1] + 0.5, Es[:, 3])):
        c1, _, _ = poly(t, n, e, 1); c2, c, cov = poly(t, n, e, 2); sc = max(1, c2 / (len(t) - 3))
        print(f'   {lab:11s} N {len(t)}: linear chi2 {c1:.1f} for {len(t)-2}, quadratic {c2:.1f} for {len(t)-3}; x^2 term {c[2]*1440:+.2f} +- {np.sqrt(cov[2,2]*sc)*1440:.2f} min')
        if lab == 'primaries':
            q = c[2] / 300 ** 2; dPdt = 2 * q / P; qp, qe = c[2] * 1440, np.sqrt(cov[2, 2] * sc) * 1440
    print(f'   primaries: dP/dt = {dPdt:.2e} (P/Pdot = {P/abs(dPdt)/365.25/1e6:.2f} Myr)')
    for lab, keep in (('sectors 8-89', lambda s: s <= 89), ('sectors 35-110', lambda s: s >= 35)):
        m = keep(Ep[:, 0]); c1, _, _ = poly(Ep[m, 2], Ep[m, 1], Ep[m, 3], 1); c2, c, _ = poly(Ep[m, 2], Ep[m, 1], Ep[m, 3], 2)
        print(f'   primaries in {lab}: linear chi2 {c1:.1f}, quadratic {c2:.1f} for {m.sum()-3}; dP/dt {2*c[2]/300**2/P:.2e}')
    # circular light-travel orbit, outer period profile (primaries and secondaries, common offset term)
    t = np.concatenate([Ep[:, 2], Es[:, 2]]); n = np.concatenate([Ep[:, 1], Es[:, 1] + 0.5]); e = np.concatenate([Ep[:, 3], Es[:, 3]])
    sec = np.concatenate([np.zeros(len(Ep)), np.ones(len(Es))])
    def chi(Po):
        best = None
        for ph in np.linspace(0, 2 * np.pi, 6, endpoint=False):
            r = least_squares(lambda p: (t - (p[0] + p[1] * n + p[2] * sec / 1440 + p[3] / 1440 * np.sin(2 * np.pi * (t - 3000) / Po + p[4]))) / e, [T0, P, 0, 2, ph])
            c = np.sum(r.fun ** 2)
            if best is None or c < best[0]: best = (c, abs(r.x[3]))
        return best
    rq = least_squares(lambda p: (t - (p[0] + p[1] * n + p[2] * sec / 1440 + p[3] * n ** 2)) / e, [T0, P, 0, 0]); cq = np.sum(rq.fun ** 2)
    rl = least_squares(lambda p: (t - (p[0] + p[1] * n + p[2] * sec / 1440)) / e, [T0, P, 0]); cl = np.sum(rl.fun ** 2)
    prof = np.array([(Po, *chi(Po)) for Po in np.exp(np.linspace(np.log(800), np.log(30000), 60))])
    m = prof[:, 1].min(); ok = prof[prof[:, 1] < m + 4 * max(1, m / (len(t) - 5))]
    print(f'\nall {len(t)} eclipses: linear chi2 {cl:.1f} for {len(t)-3}, quadratic {cq:.1f} for {len(t)-4}; circular light-travel orbit best {m:.1f} for {len(t)-5}, '
          f'outer periods within scaled delta chi2 4: {ok[:,0].min():.0f}-{ok[:,0].max():.0f} d ({ok[:,0].min()/365.25:.0f}-{ok[:,0].max()/365.25:.0f} yr), semi-amplitude {ok[:,2].min():.1f}-{ok[:,2].max():.1f} min')
    for Po, c, A in prof[::6]:
        print(f'   P_out {Po:7.0f} d: chi2 {c:7.1f}, semi-amplitude {A:.2f} min')
    az = 299792.458 * dPdt / P * 365.25       # km/s per year along the line of sight
    acc = abs(az) * 1e3 / 3.15576e7           # m/s^2
    print(f'\nas light travel, the curvature is a line-of-sight acceleration of {az:+.2f} km/s per year (systemic velocity falling); '
          f'{az*2.8:+.1f} km/s across Gaia DR3 (34 months), {az*5.5:+.1f} km/s across DR4 (66 months)')
    print(f'   a tertiary must have m3/d^2 >= {acc/(6.674e-11*1.989e30/1.496e11**2):.2e} Msun/au^2: '
          + ', '.join(f'{m3} Msun within {np.sqrt(m3*6.674e-11*1.989e30/acc)/1.496e11:.0f} au' for m3 in (0.2, 0.5, 1.0)))


if __name__ == '__main__':
    main()
