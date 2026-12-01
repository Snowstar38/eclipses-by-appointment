"""R1737 (TIC 74607679): its period from its own pixels.
Aperture photometry on 21 x 21 pixel cutouts of every TESS sector's FFI cube on MAST's public AWS bucket
(novelty/tess_cube.py; cached in ~/.cache/eba-tess/cubes), centred on tess-point's position (tess-point pixels are
1-based, cube pixels 0-based). The aperture is every pixel within 1.6 px of the star, leaving out any column with
negative or saturated median flux; the background is the per-cadence median of cutout pixels 6 px and more from the
star and below the 60th percentile; DQUALITY 0 only; a 2-d running median removes slow trends.
1. Per-pixel flux deficit at each QLP eclipse time (host-table/sparse-period-fix-events.csv: mean within +-1.5 h
   against 0.4-1.0 d either side), with the pixel where it peaks against the star's position.
2. Eclipses: hourly bins below 5 x their robust scatter (and 2%); each timed with a trapezoid (centre, depth, T14,
   ingress fraction; 30-min cadence smearing where it applies) on the unbinned points within 0.6 d.
3. Periods 1-1200 d (step 1e-4 d) that put every eclipse at one of two phases (within 0.08 d) and predict no
   eclipse where the light curve has 4 or more points within 0.08 d averaging above -5%.
4. A linear ephemeris for each eclipse family with a common period.
Needs numpy, scipy, pandas, tess-point. Run from the repository root:
  python3 reviews/duet-findings/host-table/r1737_ffi.py > reviews/duet-findings/host-table/r1737-ffi-output.txt
"""
import sys, numpy as np, pandas as pd
from scipy.optimize import least_squares
sys.path.insert(0, 'reviews/duet-findings/novelty')
import tess_cube as C

TIC, RA, DEC = 74607679, 265.60891667, -58.70425
N = 21; H = N // 2


def positions():
    from tess_stars2px import tess_stars2px_function_entry as t2p
    r = t2p(TIC, RA, DEC)
    return [(int(s), int(c), int(d), float(x), float(y)) for s, c, d, x, y in zip(r[3], r[4], r[5], r[6], r[7])]


def sector_lc(s, cam, ccd, col, row):
    r0, c0 = int(round(row)) - H, int(round(col)) - H
    d = C.cached_cutout(s, cam, ccd, r0, c0, N, 'tic74607679')
    F = d['flux']; t = (d['TSTART'] + d['TSTOP']) / 2; q = d['DQUALITY'] == 0
    tj, ti = row - r0 - 1, col - c0 - 1
    med = np.nanmedian(F[:, :, q], axis=2)
    bad = np.any(med < 0, axis=0) | np.any(med > 2e4, axis=0)
    yy, xx = np.mgrid[:N, :N]; rr = np.hypot(yy - tj, xx - ti)
    ap = (rr <= 1.6) & ~bad[None, :]
    far = (rr >= 6) & ~bad[None, :]; bk = far & (med < np.nanpercentile(med[far], 60))
    bkg = np.nanmedian(F[bk], axis=0); fl = np.nansum(F[ap] - bkg, axis=0)
    ok = q & np.isfinite(fl) & (fl > 0) & np.isfinite(bkg)
    t1, y1 = t[ok], fl[ok] / np.nanmedian(fl[ok])
    tr = np.array([np.median(y1[np.abs(t1 - x) < 1.0]) for x in t1])
    return dict(t=t1, y=y1 / tr - 1, F=F, tt=t, q=q, pos=(tj, ti), med=med, bad=np.where(bad)[0].tolist(), nap=int(ap.sum()),
                cad=float(np.median(np.diff(t1))), flux=float(np.nanmedian(fl[ok])))


def deficit_peak(L, tc):
    t, q, F = L['tt'], L['q'], L['F']
    inn = q & (np.abs(t - tc) < 1.5 / 24); out = q & (np.abs(t - tc) > 0.4) & (np.abs(t - tc) < 1.0)
    if inn.sum() < 2 or out.sum() < 5: return None
    D = np.nanmean(F[:, :, out], axis=2) - np.nanmean(F[:, :, inn], axis=2)
    D[:, L['bad']] = np.nan; D -= np.nanmedian(D)
    j, i = np.unravel_index(np.nanargmax(D), D.shape)
    sl = (slice(max(j - 1, 0), j + 2), slice(max(i - 1, 0), i + 2)); yy, xx = np.mgrid[sl]
    w = np.nan_to_num(np.clip(D[sl], 0, None))
    m = L['med'].copy(); m[:, L['bad']] = np.nan; v = np.nan_to_num(np.clip(m[sl] - np.nanmedian(m), 0, None))
    return (yy * w).sum() / w.sum(), (xx * w).sum() / w.sum(), D[j, i], np.nansum(np.clip(D, 0, None)), (yy * v).sum() / v.sum(), (xx * v).sum() / v.sum()


def trap(dt, D, T14, f12):
    a = np.abs(dt); t12 = max(f12 * T14, 1e-6); flat = T14 / 2 - t12
    return D * np.where(a <= flat, 1.0, np.where(a < T14 / 2, (T14 / 2 - a) / t12, 0.0))


def model(dt, cad, p):
    off = (np.arange(9) + 0.5) / 9 - 0.5 if cad > 0.01 else np.zeros(1)
    return -np.mean([trap(dt - p[0] + cad * o, p[1], p[2], p[3]) for o in off], axis=0) + p[4]


def time_event(t, y, tc, cad):
    m = np.abs(t - tc) < 0.6; dt = t[m] - tc
    s = least_squares(lambda p: model(dt, cad, p) - y[m], [0, 0.3, 0.3, 0.3, 0], bounds=([-0.1, 0, 0.1, 0.02, -0.05], [0.1, 1, 0.6, 0.5, 0.05]))
    s2 = np.sum(s.fun**2) / (m.sum() - 5); Cv = s2 * np.linalg.inv(s.jac.T @ s.jac)
    return tc + s.x[0], np.sqrt(Cv[0, 0]), s.x[1], s.x[2] * 24, int(m.sum())


def main():
    qev = pd.read_csv('reviews/duet-findings/host-table/sparse-period-fix-events.csv'); qev = qev[qev.review_id == 'R1737']
    LC = {}
    for s, cam, ccd, col, row in positions():
        try:
            L = sector_lc(s, cam, ccd, col, row)
        except Exception as e:
            print(f's{s}: no cube ({type(e).__name__})'); continue
        LC[s] = L
        print(f's{s} camera {cam} CCD {ccd}: star at cutout ({L["pos"][0]:.2f}, {L["pos"][1]:.2f}); {L["nap"]} px aperture, {L["flux"]:.0f} e/s; '
              f'bad columns {L["bad"]}; {len(L["t"])} cadences {L["t"].min():.2f}-{L["t"].max():.2f}, '
              f'robust rms {1.4826*np.median(np.abs(L["y"]-np.median(L["y"])))*1e3:.1f} ppt')
        for r in qev[qev.sector == s].itertuples():
            dp = deficit_peak(L, r.t)
            if dp is None: continue
            off = np.hypot(dp[0] - L['pos'][0], dp[1] - L['pos'][1])
            m = np.abs(L['t'] - r.t) < 1.5 / 24; o = (np.abs(L['t'] - r.t) > 0.4) & (np.abs(L['t'] - r.t) < 1.0)
            lo = np.hypot(dp[0] - dp[4], dp[1] - dp[5])
            print(f'   QLP eclipse {r.t:.3f} ({r.depth_ppt:.0f} ppt on QLP): flux deficit centroid ({dp[0]:.2f}, {dp[1]:.2f}), {off:.2f} px from tess-point\'s position '
                  f'and {lo:.2f} px from the light centroid of the same 3 x 3 pixels ({dp[4]:.2f}, {dp[5]:.2f}); '
                  f'({dp[2]:.0f} e/s in the peak pixel, {dp[3]:.0f} e/s in all); star aperture {(np.mean(L["y"][o])-np.mean(L["y"][m]))*1e3:+.1f} ppt')
    print()
    ev = []
    for s, L in LC.items():
        t, y = L['t'], L['y']
        b = np.floor((t - t[0]) * 24).astype(int); n = np.bincount(b); ok = n > 0
        tb = np.bincount(b, t)[ok] / n[ok]; yb = np.bincount(b, y)[ok] / n[ok]
        rb = 1.4826 * np.median(np.abs(yb - np.median(yb))); low = yb < -max(5 * rb, 0.02)
        i = 0
        while i < len(tb):
            if low[i]:
                j = i
                while j + 1 < len(tb) and low[j + 1]: j += 1
                if j - i + 1 >= 4:
                    tc0 = tb[i + np.argmin(yb[i:j + 1])]
                    tm, e, D, T14, npts = time_event(t, y, tc0, L['cad'])
                    ev.append((s, tm, e, D, T14)); print(f'eclipse s{s}: BTJD {tm:.4f} +- {e:.4f}, depth {D*1e3:.0f} ppt, T14 {T14:.2f} h ({npts} points)')
                i = j + 1
            else:
                i += 1
    ev = pd.DataFrame(ev, columns=['sector', 't', 'err', 'depth', 'T14_h'])
    T = np.concatenate([L['t'] for L in LC.values()]); Y = np.concatenate([L['y'] for L in LC.values()])
    tev = ev.t.values

    def flat(tc):
        m = np.abs(T - tc) < 0.08
        return m.sum() >= 4 and np.mean(Y[m]) > -0.05
    print()
    Ps = np.arange(1.0, 1200, 1e-4); tol = 0.08
    r = ((tev[None, :] - tev[0]) / Ps[:, None]) % 1; d0 = np.minimum(r, 1 - r) * Ps[:, None]; in0 = d0 < tol
    cand = []
    for i in range(len(Ps)):
        rest = np.where(~in0[i])[0]
        if len(rest) == 0 or np.all(np.abs(((r[i, rest] - r[i, rest[0]] + 0.5) % 1) - 0.5) * Ps[i] < tol): cand.append(i)
    groups = []
    for i in cand:
        if groups and i - groups[-1][-1] <= 20: groups[-1].append(i)
        else: groups.append([i])
    sols = []
    for g in groups:
        i = g[len(g) // 2]; P = Ps[i]; fam = in0[i]; nb = 0
        for sel in (np.where(fam)[0], np.where(~fam)[0]):
            if len(sel) == 0: continue
            for k in range(int((T.min() - tev[sel[0]]) / P) - 1, int((T.max() - tev[sel[0]]) / P) + 2):
                nb += flat(tev[sel[0]] + k * P)
        sols.append((nb, P, fam))
    sols.sort(key=lambda x: x[0])
    print(f'periods 1-1200 d putting all {len(tev)} eclipses at one or two phases: {len(groups)} groups; '
          f'predicting no eclipse on flat data: {sum(1 for s in sols if s[0] == 0)}')
    for nb, P, fam in sols[:6]:
        print(f'   P ~ {P:.4f} d: eclipses predicted on flat data {nb}; family 1 {", ".join(f"{x:.2f}" for x in tev[fam])}')
    nb, P, fam = sols[0]
    # common-period ephemeris for the two families
    f2 = ~fam; ref1, ref2 = tev[fam][0], tev[f2][0]
    n = np.round(np.where(fam, (tev - ref1) / P, (tev - ref2) / P))
    A = np.vstack([fam.astype(float), f2.astype(float), n]).T; W = 1 / ev.err.values**2
    Cm = np.linalg.inv(A.T @ (A * W[:, None])); c = Cm @ (A.T @ (W * tev)); res = tev - A @ c; chi = np.sum(W * res**2)
    sc = max(1, np.sqrt(chi / max(len(tev) - 3, 1)))
    ph2 = ((c[1] - c[0]) / c[2]) % 1
    print(f'\nephemeris: P = {c[2]:.5f} +- {np.sqrt(Cm[2,2])*sc:.5f} d; family 1 T0 {c[0]:.4f}, family 2 T0 {c[1]:.4f} (phase {ph2:.4f} after family 1); '
          f'chi2 {chi:.1f} for {len(tev)-3}')
    for (s, t, e, D, T14), f, x in zip(ev.itertuples(index=False), fam, res):
        print(f'   s{s} {t:.4f}  family {1 if f else 2}  depth {D*1e3:.0f} ppt  T14 {T14:.2f} h  O-C {x*1440:+.1f} min')
    ecw = np.pi / 2 * (ph2 - 0.5)
    print(f'   e cos w ~ {ecw:.3f} (secondary phase {ph2:.4f}); T14 family 1 {ev.T14_h[fam].mean():.2f} h, family 2 {ev.T14_h[f2].mean():.2f} h')
    for k in range(1, 40):
        for lab, t0 in (('family 1', c[0]), ('family 2', c[1])):
            tc = t0 + np.round((4380 - t0) / c[2]) * c[2] + (k - 1) * c[2]
            if 4380 < tc < 4700: print(f'   next {lab}: BTJD {tc:.3f}')
    ev.to_csv('reviews/duet-findings/host-table/r1737-ffi-eclipses.csv', index=False, float_format='%.5f')


if __name__ == '__main__':
    main()
