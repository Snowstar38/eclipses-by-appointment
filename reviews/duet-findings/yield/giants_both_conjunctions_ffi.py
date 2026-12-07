"""TIC 142761762, 231922372, 321441717 and 310212446: giants eclipsed at both of Gaia's conjunctions, from SPOC full-frame pixels.

All four were long-box leads (giant-long-box.csv) whose QLP boxes fall near scattered-light ramps or gaps.
Here every predicted window is cut out of the SPOC full-frame images on MAST's public bucket (timing/ffi_times.py's
cutout(), 21 x 21 pixels), photometered with a 1.5-pixel aperture minus the median of pixels beyond 5 pixels, and
binned to 30 min. Each contiguous segment gets its own quadratic baseline (linear under 1.5 d); the eclipses are
trapezoids with one total duration T14 and one ingress time shared by both kinds, depths D_A (conjunction A, the
companion in front) and D_B, and B allowed to sit dB days off half a period. P, T0, T14, T_in, D_A, D_B, dB and the
baselines are fitted together (scipy least_squares; errors from the Jacobian scaled by the reduced chi2).
The pixel test (depth map = per-pixel box depth over the flat core, as yield/ffi_pixel_check.py) gives the depth
centroid against the target's WCS pixel and the out-of-eclipse image centroid.

Run from the repository root (network on first run; cutouts cached in ~/.cache/eba-ffi):
python3 reviews/duet-findings/yield/giants_both_conjunctions_ffi.py
Needs numpy, scipy, astropy, tess-point. Writes giants-both-conjunctions-ffi-output.txt and giants-both-conjunctions-ffi-events-<TIC>.csv.
"""
import sys, numpy as np, pandas as pd
from scipy.optimize import least_squares
sys.path.insert(0, 'reviews/duet-findings/timing')
import ffi_times as F
HERE = 'reviews/duet-findings/yield/'
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)
G = pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv').set_index('tic')
# windows (sector, start, end) cut from the full-frame images, chosen round Gaia's conjunctions
STARS = {142761762: [(7, 1496.5, 1503.0), (34, 2235.5, 2241.0), (61, 2972.5, 2981.0), (88, 3692.0, 3699.5),
                     (88, 3712.0, 3718.2), (109, 4334.0, 4342.0), (110, 4353.0, 4361.5)],
         231922372: [(5, 1437.9, 1443.0), (5, 1456.5, 1462.8), (6, 1476.5, 1482.5), (7, 1496.0, 1502.5), (32, 2176.5, 2182.0),
                     (33, 2215.5, 2221.0), (34, 2235.0, 2240.8), (87, 3673.5, 3679.0), (88, 3692.5, 3699.0), (88, 3712.0, 3718.2),
                     (98, 4024.5, 4029.5)],
         321441717: [(22, 1905.85, 1911.4), (22, 1920.24, 1925.79), (48, 2610.76, 2616.31)],
         310212446: [(9, 1547.02, 1553.24), (9, 1565.61, 1568.44), (10, 1584.2, 1590.43), (11, 1602.8, 1609.02), (35, 2272.15, 2278.38),
                     (37, 2309.34, 2315.56), (37, 2327.93, 2332.57), (63, 3015.88, 3022.1), (63, 3034.47, 3040.7), (64, 3053.06, 3059.29),
                     (89, 3722.42, 3728.64), (89, 3741.01, 3746.94), (90, 3759.6, 3765.83)],
         283695353: [(61, 2971.44, 2977.02), (61, 2985.05, 2988.22), (88, 3693.18, 3698.76), (88, 3706.8, 3712.38),
                     (109, 4319.6, 4325.18), (109, 4333.22, 4338.8), (110, 4346.83, 4352.42), (110, 4360.45, 4366.04)],
         126448292: [(7, 1511.75, 1516.06), (34, 2242.3, 2248.57), (61, 2968.89, 2975.5), (88, 3697.45, 3703.9),
                     (108, 4309.45, 4317.7), (109, 4338.59, 4345.28)]}
# left out: TIC 231922372's sector-98 conjunction B (BTJD 4006.7), where the sky ramps and the aperture photometry
# disagrees by 15 ppt between radii, TIC 142761762's sector-109 conjunction B (BTJD 4318.4, before the sector's first frame),
# TIC 321441717's sector-48 conjunction A (BTJD 2626.2), whose ingress falls in the orbit-start scattered light,
# TIC 283695353's sector-8 conjunction B (BTJD 1530.7), which follows the sector's mid gap on a 0.1-mag ramp,
# and the scattered-light ends of TIC 126448292's sector-34, 61 and 88 windows (before BTJD 2242.3, after 2975.5 and 3703.9)
GUESS = {142761762: dict(P=38.88, T0=2238.25, T14=1.9, Tin=0.33, DA=0.010, DB=0.030),
         231922372: dict(P=38.88, T0=2237.50, T14=2.2, Tin=0.25, DA=0.005, DB=0.005),
         321441717: dict(P=28.754, T0=1907.39, T14=1.8, Tin=0.3, DA=0.045, DB=0.085),
         310212446: dict(P=37.186, T0=2294.36, T14=2.1, Tin=0.25, DA=0.002, DB=0.006),
         283695353: dict(P=27.2356, T0=4322.81, T14=1.45, Tin=0.1, DA=0.003, DB=0.010),
         126448292: dict(P=58.28, T0=4312.36, T14=3.0, Tin=0.25, DA=0.003, DB=0.007)}


def phot(d, R=1.5):
    t, im = d['t'], d['im'].astype(float); o = np.argsort(t); t, im = t[o], im[o]
    yy, xx = np.mgrid[:im.shape[1], :im.shape[2]]; med = np.nanmedian(im, 0); x, y = float(d['x']), float(d['y'])
    for _ in range(3):
        w = np.clip(med - np.median(med), 0, None) * (np.hypot(xx - x, yy - y) < 2.5)
        x, y = (w * xx).sum() / w.sum(), (w * yy).sum() / w.sum()
    r = np.hypot(xx - x, yy - y)
    fl = (im[:, r <= R] - np.nanmedian(im[:, r > 5], axis=1)[:, None]).sum(1); ok = np.isfinite(fl)
    t, fl = t[ok], fl[ok] / np.median(fl[ok])
    k = np.floor((t - t[0]) / (30 / 1440)).astype(int); n = np.bincount(k); g = n > 0
    return np.bincount(k, t)[g] / n[g], np.bincount(k, fl)[g] / n[g]


def depth_map(d, t0, T14, win):
    t, im = d['t'], d['im'].astype(float); o = np.argsort(t); t, im = t[o], im[o]
    med = np.nanmedian(im, 0); im = im - np.nanmedian(im[:, med < np.nanpercentile(med, 30)], axis=1)[:, None, None]
    dt = t - t0; core = np.abs(dt) < 0.42 * T14
    good = (core | (np.abs(dt) > 0.6 * T14)) & (np.abs(dt) < win) & np.all(np.isfinite(im.reshape(len(t), -1)), axis=1)
    A = np.vstack([np.ones(good.sum()), dt[good], dt[good] ** 2, core[good].astype(float)]).T
    Y = im[good].reshape(good.sum(), -1); c, *_ = np.linalg.lstsq(A, Y, rcond=None)
    r = Y - A @ c; s2 = np.sum(r ** 2, 0) / (len(Y) - 4); cov = np.linalg.inv(A.T @ A)[3, 3]
    oot = np.nanmedian(im[good & ~core], 0)
    return -c[3].reshape(med.shape), np.sqrt(s2 * cov).reshape(med.shape), oot


def trap(t, t0, T14, Tin):
    x = np.abs(t - t0); return np.clip((T14 / 2 - x) / max(Tin, 1e-3), 0, 1)


def segments(t):
    cut = np.where(np.diff(t) > 0.1)[0] + 1
    return np.split(np.arange(len(t)), cut)


for tic, wins in STARS.items():
    r = G.loc[tic]; ra, dec = float(r.ra), float(r.dec)
    P_(f'TIC {tic} (Gaia DR3 {int(r.source_id)}): G {r.phot_g_mean_mag:.2f}, BP-RP {r.bp_rp:.3f}, parallax {r.parallax:.3f} mas; '
       f'Gaia SB1 P {r.period:.4f} +- {r.period_error:.4f} d, e {r.eccentricity:.3f} +- {r.eccentricity_error:.3f}, K1 {r.semi_amplitude_primary:.1f} km/s')
    fm = 1.0361e-7 * r.semi_amplitude_primary ** 3 * r.period * (1 - r.eccentricity ** 2) ** 1.5
    P_(f'  mass function {fm:.3f} Msun')
    tp = F.t2p(0, ra, dec); pos = {int(s): (int(c), int(k), cp, rp) for s, c, k, cp, rp in zip(tp[3], tp[4], tp[5], tp[6], tp[7])}
    T, Y, SEG, CUT = [], [], [], {}
    for s, a, b in wins:
        cam, ccd, cp, rp = pos[s]
        d = F.cutout(f'TIC{tic}', s, cam, ccd, cp, rp, [(a, b)], H=10, ra=ra, dec=dec, tag=f'-w{a:.0f}')
        CUT[(s, a)] = d
        t, y = phot(d)
        for idx in segments(t):
            if len(idx) < 8 or t[idx].max() - t[idx].min() < 1.0: continue
            T.append(t[idx]); Y.append(y[idx]); SEG.append((s, a))
    g = GUESS[tic]
    nseg = len(T)

    def model(p, i):
        P, T0, T14, Tin, DA, DB, dB = p[:7]
        t = T[i]; n = np.round((t.mean() - T0) / P)
        ecl = 0 * t
        for m in (n - 1, n, n + 1):
            ecl = ecl + DA * trap(t, T0 + m * P, T14, Tin) + DB * trap(t, T0 + (m + 0.5) * P + dB, T14, Tin)
        c = p[7 + 3 * i: 10 + 3 * i]; x = t - t.mean()
        span = t.max() - t.min(); base = c[0] + c[1] * x + (c[2] * x * x if span > 1.5 else 0)
        return base * (1 - ecl)

    def res(p): return np.concatenate([Y[i] - model(p, i) for i in range(nseg)])
    p0 = [g['P'], g['T0'], g['T14'], g['Tin'], g['DA'], g['DB'], 0.0] + [1, 0, 0] * nseg
    lo = [g['P'] - 0.4, g['T0'] - 1, 0.8, 0.02, -0.02, -0.02, -1] + [0.5, -1, -1] * nseg
    hi = [g['P'] + 0.4, g['T0'] + 1, 3.5, 1.0, 0.3, 0.3, 1] + [1.5, 1, 1] * nseg
    f = least_squares(res, p0, bounds=(lo, hi), x_scale='jac')
    # clip points more than 5 robust sigma from the first fit (single-cadence jumps, cosmic rays), then refit
    for i in range(nseg):
        rr_ = Y[i] - model(f.x, i); k = np.abs(rr_ - np.median(rr_)) < 5 * 1.4826 * np.median(np.abs(rr_ - np.median(rr_)))
        T[i], Y[i] = T[i][k], Y[i][k]
    f = least_squares(res, f.x, bounds=(lo, hi), x_scale='jac')
    rr = f.fun; dof = len(rr) - len(f.x); s2 = np.sum(rr ** 2) / dof
    cov = np.linalg.pinv(f.jac.T @ f.jac) * s2; e = np.sqrt(np.diag(cov))
    nm = ['P', 'T0', 'T14', 'T_in', 'D_A', 'D_B', 'dB']
    P_(f'  joint fit over {nseg} segments, {len(rr)} 30-min points, rms {np.sqrt(s2) * 1e3:.2f} ppt (per segment: ' +
       ', '.join(f's{SEG[i][0]} {1e3 * np.std(Y[i] - model(f.x, i)):.1f}' for i in range(nseg)) + '):')
    for k in range(7):
        v, u = f.x[k], e[k]
        if k in (4, 5): P_(f'    {nm[k]} = {v * 1e3:.2f} +- {u * 1e3:.2f} ppt')
        elif k in (2, 3, 6): P_(f'    {nm[k]} = {v:.3f} +- {u:.3f} d ({v * 24:.1f} h)')
        else: P_(f'    {nm[k]} = {v:.4f} +- {u:.4f}')
    Pf, T0f = f.x[0], f.x[1]
    P_(f'  fitted P against Gaia: {(Pf - r.period) / np.hypot(e[0], r.period_error):+.1f} sigma')
    # Gaia conjunction A, as giant_long_box.py
    ee = float(r.eccentricity); w = np.radians(float(r.arg_periastron)); nu = np.pi / 2 - w
    E = 2 * np.arctan(np.sqrt((1 - ee) / (1 + ee)) * np.tan(nu / 2)); M = E - ee * np.sin(E)
    tA = r.t_periastron + 389.0 + M / (2 * np.pi) * r.period
    nA = np.round((T0f - tA) / r.period); tAp = tA + nA * r.period
    P_(f'  Gaia conjunction A propagated to the fitted epoch: {tAp:.2f} BTJD, fitted T0 {T0f:.3f} '
       f'({T0f - tAp:+.2f} d; the conjunction time carries about P/(2 pi sig) = {r.period / (2 * np.pi * r.significance):.2f} d plus the period error over {abs(nA):.0f} cycles); '
       f'at Gaia\'s reference epoch (BTJD {tA:.1f}) the eclipse ephemeris lies {T0f - np.round((T0f - tA) / Pf) * Pf - tA:+.2f} d from Gaia\'s conjunction A')
    # per-event depths: refit each segment set with the shape fixed
    rows = []
    for (s, a), d in CUT.items():
        idx = [i for i in range(nseg) if SEG[i] == (s, a)]
        tt = np.concatenate([T[i] for i in idx]); kind, tc = None, None
        for m in range(-80, 80):
            for kd, t0 in (('A', T0f + m * Pf), ('B', T0f + (m + 0.5) * Pf + f.x[6])):
                if tt.min() - 0.5 < t0 < tt.max() + 0.5: kind, tc = kd, t0
        if kind is None: continue
        inside = np.sum(np.abs(tt - tc) < f.x[2] / 2)
        # this event's own depth: its segments' baselines and one depth free, shape and time fixed by the joint fit
        dep, dep_e = np.nan, np.nan
        if inside >= 10:
            cols, yv, blocks = [], [], []
            for i in idx:
                x = T[i] - T[i].mean(); sh = trap(T[i], tc, f.x[2], f.x[3])
                blocks.append((x, sh, T[i].max() - T[i].min() > 1.5)); yv.append(Y[i])
            nb = sum(3 if b[2] else 2 for b in blocks); n = sum(len(b[0]) for b in blocks)
            A = np.zeros((n, nb + 1)); o = c = 0
            for (x, sh, q) in blocks:
                m = len(x); A[o:o + m, c] = 1; A[o:o + m, c + 1] = x
                if q: A[o:o + m, c + 2] = x * x
                A[o:o + m, -1] = -sh; o += m; c += 3 if q else 2
            yy_ = np.concatenate(yv); cc, *_ = np.linalg.lstsq(A, yy_, rcond=None)
            rs = yy_ - A @ cc; cv = np.linalg.inv(A.T @ A) * np.sum(rs ** 2) / max(n - nb - 1, 1)
            dep, dep_e = cc[-1] / cc[0] * 1e3, np.sqrt(cv[-1, -1]) / cc[0] * 1e3
        dm, de, oot = depth_map(d, tc, f.x[2], 2.5)
        yy, xx = np.mgrid[:21, :21]; x0, y0 = float(d['x']), float(d['y'])
        pr, pc = np.unravel_index(np.argmax(np.where(np.hypot(xx - x0, yy - y0) < 2, oot, -1e9)), oot.shape)
        c5 = (np.abs(xx - pc) <= 2) & (np.abs(yy - pr) <= 2)
        wi = np.clip(oot - np.median(oot), 0, None) * c5; cx, cy = (wi * xx).sum() / wi.sum(), (wi * yy).sum() / wi.sum()
        wd = np.clip(dm, 0, None) * c5; dx, dy = (wd * xx).sum() / wd.sum(), (wd * yy).sum() / wd.sum()
        rows.append(dict(tic=tic, sector=s, kind=kind, t_pred=round(tc, 3), points_in_eclipse=int(inside),
                         depth_ppt=round(dep, 2), depth_err_ppt=round(dep_e, 2),
                         depthmap_to_target_px=round(np.hypot(dx - x0, dy - y0), 2), image_to_target_px=round(np.hypot(cx - x0, cy - y0), 2)))
        P_(f'    s{s} {kind} at {tc:.3f}: {inside} binned points inside, depth {dep:.2f} +- {dep_e:.2f} ppt; depth-map centroid {np.hypot(dx - x0, dy - y0):.2f} px from the '
           f'target WCS pixel, out-of-eclipse image centroid {np.hypot(cx - x0, cy - y0):.2f} px')
    pd.DataFrame(rows).to_csv(HERE + f'giants-both-conjunctions-ffi-events-{tic}.csv', index=False)
    nxt = [T0f + m * Pf for m in range(0, 200) if 4370 < T0f + m * Pf < 4600]
    nB = [T0f + (m + 0.5) * Pf + f.x[6] for m in range(0, 200) if 4370 < T0f + (m + 0.5) * Pf + f.x[6] < 4600]
    P_('  next conjunction-A eclipses (BTJD): ' + ', '.join(f'{x:.2f}' for x in nxt[:4]) + '; next B: ' + ', '.join(f'{x:.2f}' for x in nB[:4]))
    P_('')
# are matching Gaia orbits near 38.9 d common? conjunction phases of every main-search orbit within 0.3 d of it
from scipy.stats import kstest
g = G.reset_index(); g = g[((g.period - 38.87).abs() < 0.3) & g.t_periastron.notna()].copy()
e_ = g.eccentricity.fillna(0); w_ = np.radians(g.arg_periastron.fillna(90)); nu_ = np.pi / 2 - w_
E_ = 2 * np.arctan(np.sqrt((1 - e_) / (1 + e_)) * np.tan(nu_ / 2)); g['tA'] = g.t_periastron + 389 + (E_ - e_ * np.sin(E_)) / (2 * np.pi) * g.period
ph = ((g.tA - 2238.0) / g.period) % 1
P_(f'Main-search Gaia orbits within 0.3 d of 38.87 d: {len(g)}; conjunction-A phase at BTJD 2238 against uniform: KS p = {kstest(ph, "uniform").pvalue:.2f}; '
   f'{int(((ph < 0.03) | (ph > 0.97)).sum())} within 0.03 in phase of BTJD 2238 (both giants among them; {len(g) * 0.06:.1f} expected)')
open(HERE + 'giants-both-conjunctions-ffi-output.txt', 'w').write('\n'.join(OUT) + '\n')
