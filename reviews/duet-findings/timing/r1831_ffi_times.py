"""R1831 (TIC 278660532; ground-survey SB2, 4.632931 d with a 30.6 ppt secondary at phase 0.500): its eclipse times in
every TESS sector from 2018 to 2026, measured one way on the FFI cubes, primaries and secondaries timed separately.

Same machinery as timing/r596_ffi_times.py: 15 x 15 pixel cutouts of the FFI cubes on MAST's public AWS bucket
(novelty/tess_cube.py; sectors from tess-point: 1, 13, 27, 67, 94, 95, 101-104), cached in ~/.cache/eba-tess/cubes;
aperture within 1.5 px of the brightest central pixel and above 15% of it; each cadence moved from the CCD's
barycentric reference pixel to the star. Eclipses: a symmetrised template from sectors 67, 94 and 95 (200-s cadence)
fitted to each eclipse with both sides covered, with a free shift, depth scale and linear baseline, smeared over the
cadence in the 30- and 10-minute sectors. Sectors 101-104 (2026) are held out of the ephemeris that predicts them.
Needs numpy, scipy, astropy, tess-point. Run from the repository root:
  python3 reviews/duet-findings/timing/r1831_ffi_times.py > reviews/duet-findings/timing/r1831-ffi-times-output.txt
Writes timing/r1831-ffi-times.csv (one row per eclipse).
"""
import sys, numpy as np
from scipy.optimize import least_squares
from astropy.time import Time
from astropy.coordinates import get_body_barycentric
from tess_stars2px import tess_stars2px_function_entry as t2p, tess_stars2px_reverse_function_entry as rev
sys.path.insert(0, 'reviews/duet-findings/novelty')
import tess_cube as C

RA, DEC = 328.883917, -68.815722
TAG = 'tic278660532'
P0, T00 = 4.632931, 1334.44346        # host-table/ground-sb2-events-output.txt (QLP, sectors 1-95)
HOLD = (101, 102, 103, 104)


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


def template(D, T0, P, secs=(67, 94, 95), half=0.2):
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


def lin(E):
    w = 1 / E[:, 3] ** 2; A = np.vstack([np.ones(len(E)), E[:, 1]]).T
    C_ = np.linalg.inv(A.T @ (A * w[:, None])); c = C_ @ (A.T @ (w * E[:, 2]))
    chi = np.sum(w * (E[:, 2] - A @ c) ** 2)
    return c, C_ * max(1, chi / (len(E) - 2)), chi


def main():
    D = load()
    T0, P = T00, P0
    out = {}
    for lab, off in (('primary', 0.0), ('secondary', 0.5)):
        t0 = T0 + off * P
        for _ in range(3):
            g, tm = template(D, t0, P); E = time_events(D, t0, P, g, tm)
            fit = E[~np.isin(E[:, 0], HOLD)]; c, _, _ = lin(fit); t0 = c[0]
            if lab == 'primary': P = c[1]
        out[lab] = E
        print(f'{lab}: template depth {-tm.min()*1e3:.0f} ppt, {len(E)} eclipses timed '
              f'({np.isin(E[:, 0], HOLD).sum()} in the held-out 2026 sectors)')
    Ep, Es = out['primary'], out['secondary']
    with open('reviews/duet-findings/timing/r1831-ffi-times.csv', 'w') as f:
        f.write('kind,sector,cycle,t_mid_btjd,err_min,depth_scale,n_points\n')
        for lab, E, o in (('primary', Ep, 0), ('secondary', Es, 0.5)):
            for r in E:
                f.write(f'{lab},{int(r[0])},{r[1]+o:.1f},{r[2]:.6f},{r[3]*1440:.3f},{r[4]:.4f},{int(r[5])}\n')

    # 1. held-out test: a linear ephemeris from sectors 1-95 predicts the 2026 eclipses
    fp = Ep[~np.isin(Ep[:, 0], HOLD)]; (a, b), cov, chi = lin(fp)
    print(f'\nprimary linear ephemeris from sectors 1-95 ({len(fp)} eclipses): T0 {a:.6f}, P {b:.7f} +- {np.sqrt(cov[1,1]):.7f} d; chi2 {chi:.1f} for {len(fp)-2}')
    for lab, E, o in (('primaries', Ep, 0), ('secondaries', Es, 0.5)):
        h = E[np.isin(E[:, 0], HOLD)]
        if not len(h): continue
        n = h[:, 1] + o; pred = a + b * n; perr = np.sqrt(cov[0, 0] + n ** 2 * cov[1, 1] + 2 * n * cov[0, 1]) * 1440
        oc = (h[:, 2] - pred) * 1440; w = 1 / (h[:, 3] * 1440) ** 2
        print(f'   2026 {lab}: {len(h)} timed, O - C mean {np.sum(oc*w)/w.sum():+.2f} +- {w.sum()**-0.5:.2f} min '
              f'(prediction error {np.median(perr):.2f} min); mean depth scale {np.mean(h[:,4]):.3f}')
    # 2. the tabled 9.27-d period: alternate primaries
    for par in (0, 1):
        m = (Ep[:, 1] % 2) == par
        print(f'   {"even" if par == 0 else "odd"} primaries: mean depth scale {np.mean(Ep[m,4]):.3f} +- {np.std(Ep[m,4])/np.sqrt(m.sum()):.3f} ({m.sum()})')

    # 3. sector means and curvature, all sectors
    (a, b), _, _ = lin(Ep)
    ocp = (Ep[:, 2] - (a + b * Ep[:, 1])) * 1440
    ocs = (Es[:, 2] - (a + b * (Es[:, 1] + 0.5))) * 1440; ws = 1 / (Es[:, 3] * 1440) ** 2; so = np.sum(ocs * ws) / ws.sum(); ocs -= so
    print(f'\nall sectors, primary ephemeris T0 {a:.6f}, P {b:.7f} d. Sector means of O - C (min); secondaries less their mean offset ({so:+.2f} min from phase 0.5):')
    for s in np.unique(Ep[:, 0]):
        mp = Ep[:, 0] == s; ms = Es[:, 0] == s; wp = 1 / (Ep[mp, 3] * 1440) ** 2; wq = 1 / (Es[ms, 3] * 1440) ** 2
        yr = Time(np.mean(Ep[mp, 2]) + 2457000, format='jd').decimalyear
        sm = f'{np.sum(ocs[ms]*wq)/wq.sum():+6.2f} +- {wq.sum()**-0.5:.2f}' if ms.sum() else '   none'
        print(f'   s{int(s):3d} ({yr:.1f})  primaries {mp.sum():2d}: {np.sum(ocp[mp]*wp)/wp.sum():+6.2f} +- {wp.sum()**-0.5:.2f}   secondaries {ms.sum():2d}: {sm}')
    t = np.concatenate([Ep[:, 2], Es[:, 2]]); n = np.concatenate([Ep[:, 1], Es[:, 1] + 0.5]); e = np.concatenate([Ep[:, 3], Es[:, 3]])
    sec = np.concatenate([np.zeros(len(Ep)), np.ones(len(Es))])
    rl = least_squares(lambda p: (t - (p[0] + p[1] * n + p[2] * sec / 1440)) / e, [a, b, so]); cl = np.sum(rl.fun ** 2)
    rq = least_squares(lambda p: (t - (p[0] + p[1] * n + p[2] * sec / 1440 + p[3] * n ** 2)) / e, [a, b, so, 0]); cq = np.sum(rq.fun ** 2)
    J = rq.jac; cv = np.linalg.inv(J.T @ J) * max(1, cq / (len(t) - 4)); q, qe = rq.x[3], np.sqrt(cv[3, 3])
    dPdt = 2 * q / b
    print(f'\nall {len(t)} eclipses: linear chi2 {cl:.1f} for {len(t)-3}; quadratic {cq:.1f} for {len(t)-4}, '
          f'n^2 term {q*86400:.2e} +- {qe*86400:.2e} s (dP/dt {dPdt:.2e} +- {2*qe/b:.2e})')

    def chi_lt(Po):
        best = None
        for ph in np.linspace(0, 2 * np.pi, 8, endpoint=False):
            r = least_squares(lambda p: (t - (p[0] + p[1] * n + p[2] * sec / 1440 + p[3] / 1440 * np.sin(2 * np.pi * (t - 3000) / Po + p[4]))) / e,
                              [a, b, so, 3, ph])
            c = np.sum(r.fun ** 2)
            if best is None or c < best[0]: best = (c, abs(r.x[3]), r.x)
        return best
    prof = [(Po, *chi_lt(Po)) for Po in np.exp(np.linspace(np.log(300), np.log(20000), 90))]
    cs = np.array([p[1] for p in prof]); k = int(np.argmin(cs)); m = cs[k]; dof = len(t) - 5
    ok = [p for p in prof if p[1] < m + 4 * max(1, m / dof)]
    print(f'circular light-travel orbit: best P_out {prof[k][0]:.0f} d, chi2 {m:.1f} for {dof}, semi-amplitude {prof[k][2]:.2f} min; '
          f'outer periods within scaled delta chi2 4: {min(p[0] for p in ok):.0f}-{max(p[0] for p in ok):.0f} d')
    for Po, c, A, _ in prof[::8]:
        print(f'   P_out {Po:7.0f} d: chi2 {c:8.1f}, semi-amplitude {A:.2f} min')
    for lab, keep in (('without the 2026 sectors', lambda s: ~np.isin(s, HOLD)),):
        mm = keep(Ep[:, 0]); EE = Ep[mm]
        r = least_squares(lambda p: (EE[:, 2] - (p[0] + p[1] * EE[:, 1] + p[2] * EE[:, 1] ** 2)) / EE[:, 3], [a, b, 0])
        h = Ep[np.isin(Ep[:, 0], HOLD)]
        if len(h):
            pr = r.x[0] + r.x[1] * h[:, 1] + r.x[2] * h[:, 1] ** 2; w = 1 / (h[:, 3] * 1440) ** 2
            print(f'quadratic from sectors 1-95 predicts the 2026 primaries to {np.sum((h[:,2]-pr)*1440*w)/w.sum():+.2f} +- {w.sum()**-0.5:.2f} min')

    # 4. primaries alone (the secondaries are 30 ppt deep and their errors understated): curvature, its meaning
    t1, n1, e1 = Ep[:, 2], Ep[:, 1], Ep[:, 3]
    A = np.vstack([np.ones_like(n1), n1, n1 ** 2]).T / e1[:, None]
    c, *_ = np.linalg.lstsq(A, t1 / e1, rcond=None); chi2 = np.sum((t1 / e1 - A @ c) ** 2)
    chi1 = np.sum((t1 / e1 - A[:, :2] @ np.linalg.lstsq(A[:, :2], t1 / e1, rcond=None)[0]) ** 2)
    cv = np.linalg.inv(A.T @ A) * max(1, chi2 / (len(t1) - 3)); q, qe = c[2], np.sqrt(cv[2, 2])
    Pp = c[1]; dPdt = 2 * q / Pp; dPe = 2 * qe / Pp
    acc = 299792458.0 * dPdt / (Pp * 86400)                      # m/s^2 along the line of sight
    print(f'\nprimaries alone ({len(t1)}): linear chi2 {chi1:.1f}, quadratic {chi2:.1f} for {len(t1)-3}; '
          f'dP/dt = {dPdt:.3e} +- {dPe:.1e} ({dPdt*365.25*86400:.2f} s per year; P/Pdot {Pp/dPdt/365.25/1e6:.2f} Myr)')
    span = (t1.max() - t1.min()) / 365.25
    print(f'   period change across the {span:.1f}-yr span: dP/P = {dPdt*(t1.max()-t1.min())/Pp:.1e}')
    print(f'   as light travel: line-of-sight acceleration {acc:.2e} m/s^2 = {acc*3.15576e7/1e3:+.2f} km/s per year (receding faster); '
          f'{acc*3.15576e7/1e3*5.5:+.1f} km/s across Gaia DR4 (66 months)')
    k = acc / (6.674e-11 * 1.989e30 / 1.496e11 ** 2)
    print(f'   a tertiary must have m3/d^2 >= {k:.2e} Msun/au^2: ' + ', '.join(
        f'{m3} Msun within {np.sqrt(m3 / k):.0f} au' for m3 in (0.1, 0.2, 0.5, 1.0)))
    Min = 0.97 + 0.75                                              # TIC mass of the primary plus a K-dwarf secondary (depth ratio)
    for m3 in (0.2, 0.5, 1.0):
        d = np.sqrt(m3 / k); Pout = np.sqrt(d ** 3 / (Min + m3))
        print(f'   m3 {m3} Msun at the largest separation, {d:.0f} au: a circular orbit there has P_out {Pout:.0f} yr and a '
              f'light-travel semi-amplitude of ~{m3/(Min+m3)*d*499.0/60:.0f} min')
    def chi_lt(Po):
        best = None
        for ph in np.linspace(0, 2 * np.pi, 8, endpoint=False):
            r = least_squares(lambda p: (t1 - (p[0] + p[1] * n1 + p[2] / 1440 * np.sin(2 * np.pi * (t1 - 3000) / Po + p[3]))) / e1, [c[0], Pp, 3, ph])
            if best is None or np.sum(r.fun ** 2) < best[0]: best = (np.sum(r.fun ** 2), abs(r.x[2]))
        return best
    prof = [(Po, *chi_lt(Po)) for Po in np.exp(np.linspace(np.log(500), np.log(30000), 70))]
    m = min(p[1] for p in prof); ok = [p for p in prof if p[1] < m + 4 * max(1, m / (len(t1) - 4))]
    print(f'   circular light-travel orbit on the primaries: best chi2 {m:.1f} for {len(t1)-4}; outer periods within scaled delta chi2 4: '
          f'{min(p[0] for p in ok):.0f}-{max(p[0] for p in ok):.0f} d ({min(p[0] for p in ok)/365.25:.0f}-{max(p[0] for p in ok)/365.25:.0f} yr), '
          f'semi-amplitude {min(p[2] for p in ok):.1f}-{max(p[2] for p in ok):.1f} min')
    hm = np.isin(Ep[:, 0], HOLD); A0 = A[~hm]; c0, *_ = np.linalg.lstsq(A0, (t1 / e1)[~hm], rcond=None)
    pr = c0[0] + c0[1] * n1[hm] + c0[2] * n1[hm] ** 2; w = 1 / (e1[hm] * 1440) ** 2
    print(f'   quadratic on the 2018-2025 primaries predicts the 18 primaries of 2026 to {np.sum((t1[hm]-pr)*1440*w)/w.sum():+.2f} +- {w.sum()**-0.5:.2f} min '
          f'(a straight line: +3.47)')


if __name__ == '__main__':
    main()
