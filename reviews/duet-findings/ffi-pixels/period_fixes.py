"""Eclipse clocks for the accepted systems whose catalogue ephemerides miss their eclipses in the FFI-cube test
(ffi_ephemeris_test.py), and the pixels of R1728.

Light: QLP SAP flux (qlp_lc.py, every sector to 98, quality 0) and the 2026 FFI-cube photometry of
ffi_ephemeris_test.py; each light curve divided by a running median (width max(1 d, 4 D)). Each eclipse is timed by
mirror symmetry (the centre that best matches the egress to the reflected ingress, 0.0005-d grid) and a line is fitted
through the eclipse times (errors from the scatter). For R1627 and R1032 every period from 2 to 120 d that puts all
the timed eclipses within 0.015 d of one clock and predicts no eclipse inside the data where none is seen is listed.
R1728: the sector-mean difference image (out of eclipse minus in eclipse, as in ffi_ephemeris_test.py) and
out-of-eclipse image, 7 x 7 pixels round the target.

Run from the repository root: python3 reviews/duet-findings/ffi-pixels/period_fixes.py   (network; numpy, pandas)
Writes period-fixes-output.txt."""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import qlp_lc as Q, ffi_ephemeris_test as T
OUT = []
def P_(s=''): print(s, flush=True); OUT.append(s)


def flat(t, f, w):
    return np.array([f[i] - np.median(f[np.abs(t - t[i]) < w / 2]) for i in range(len(t))])


def tmid(t, y, c, D):
    m = np.abs(t - c) < 1.2 * D; tt, yy = t[m], y[m]; best = None
    for tc in np.arange(c - D / 2, c + D / 2, 0.0005):
        a = tt - tc; L, R = a < 0, a > 0
        if L.sum() < 3 or R.sum() < 3: continue
        r = np.mean((yy[R] - np.interp(a[R], -a[L][::-1], yy[L][::-1])) ** 2)
        if best is None or r < best[0]: best = (r, tc)
    return None if best is None else best[1]


def light(rid, tic, D):
    sets = []
    for s, p in Q.sectors(tic):
        d = Q.read(p); ok = (d['QUALITY'] == 0) & np.isfinite(d['SAP_FLUX']) & np.isfinite(d['TIME'])
        if ok.sum() < 100: continue
        t = d['TIME'][ok]; f = d['SAP_FLUX'][ok] / np.nanmedian(d['SAP_FLUX'][ok]) - 1
        sets.append((f'QLP s{s}', t, flat(t, f, max(1.0, 4 * D))))
    cov = pd.read_csv(os.path.join(HERE, 'ffi-coverage.csv'))
    for _, x in cov[(cov.review_id == rid) & (cov['sample'].astype(str) == '2026')].iterrows():
        t, f, r, rc = T.cutout(rid, x.sector, x.cam, x.ccd, x.col, x.row); L = T.lightcurve(t, f, r)
        if L: sets.append((f'cube s{x.sector}', L[0], flat(L[0], L[1], max(1.0, 4 * D))))
    return sets


def fit(T_, P0):
    n = np.round((T_ - T_[0]) / P0); A = np.vstack([np.ones_like(n), n]).T
    c = np.linalg.lstsq(A, T_, rcond=None)[0]; r = T_ - A @ c
    s = np.sqrt((r ** 2).sum() / max(1, len(T_) - 2)) if len(T_) > 2 else 0.003
    return c, np.sqrt(np.diag(max(s, 0.001) ** 2 * np.linalg.inv(A.T @ A))), r * 1440, n


def clocks(T_, sets, lo=2, hi=120):
    tt = np.concatenate([t for _, t, _ in sets]); out = []; last = -1
    for P in np.arange(lo, hi, 1e-5):
        ph = ((T_ - T_[0]) / P + 0.5) % 1 - 0.5
        if np.abs(ph * P).max() < 0.015:
            c = T_[0] + np.arange(np.floor((tt.min() - T_[0]) / P), np.ceil((tt.max() - T_[0]) / P) + 1) * P
            seen = [x for x in c if np.min(np.abs(tt - x)) < 0.02]
            if all(np.min(np.abs(T_ - x)) < 0.2 for x in seen) and P - last > 0.002: out.append(round(P, 4)); last = P
    return out


def system(rid, tic, D, guesses, table, kinds=None):
    sets = light(rid, tic, D); ev = []
    for g, kind in guesses:
        for nm, t, y in sets:
            if t.min() + D < g < t.max() - D:
                tc = tmid(t, y, g, D)
                if tc is not None:
                    m = np.abs(t - tc) < 0.3 * D; ev.append((kind, nm, tc, -y[m].mean() * 1e3))
    e = pd.DataFrame(ev, columns=['kind', 'light', 'btjd', 'depth_ppt'])
    P_(f'{rid} (TIC {tic}); table ephemeris P = {table[0]} d, epoch {table[1]}')
    for _, x in e.iterrows():
        P_(f'  {x.kind:7s} {x.light:9s} BTJD {x.btjd:.4f}  {x.depth_ppt:6.1f} ppt  phase on the table ephemeris '
           f'{((x.btjd - table[1]) / table[0]) % 1:.3f}')
    return e, sets


def main():
    # R1627: deep and shallow eclipses of an eccentric orbit
    e, sets = system('R1627', 12157630, 0.2,
                     [(1468.974, 'deep'), (2204.752, 'shallow'), (2225.495, 'deep'), (3680.368, 'deep'),
                      (4349.612, 'deep'), (4357.949, 'shallow')], (20.783596, 3659.57797))
    deep = e[e.kind == 'deep'].btjd.values
    P_(f'  clocks through the deep eclipses with no missed eclipse (2-120 d): {clocks(deep, sets)}')
    c, err, r, n = fit(deep, 29.0973)
    P_(f'  fit: T0 = BTJD {c[0]:.5f} +- {err[0]:.5f}, P = {c[1]:.7f} +- {err[1]:.7f} d; cycles {n.astype(int).tolist()}; '
       f'residuals {np.round(r, 1).tolist()} min')
    sh = e[e.kind == 'shallow'].btjd.values
    P_(f'  shallow eclipses at phase {np.round(((sh - c[0]) / c[1]) % 1, 5).tolist()}; e cos w ~ pi/2 (phase - 0.5) = '
       f'{np.pi / 2 * (((sh - c[0]) / c[1]) % 1 - 0.5).mean():.3f}')
    P_()
    # R1032: one ~50 ppt eclipse per sector
    e, sets = system('R1032', 273356904, 0.1, [(1830.473, 'eclipse'), (2917.965, 'eclipse'), (3306.357, 'eclipse')],
                     (13.467878, 3286.32825))
    tt = e.btjd.values
    P_(f'  clocks with no missed eclipse (2-120 d): {clocks(tt, sets)}')
    c, err, r, n = fit(tt, 19.4193)
    P_(f'  fit: T0 = BTJD {c[0]:.4f} +- {err[0]:.4f}, P = {c[1]:.5f} +- {err[1]:.5f} d; residuals {np.round(r, 1).tolist()} min')
    for nm, t, y in sets:
        for k in range(int(np.floor((t.min() - 3286.32825) / 13.467878)), int(np.ceil((t.max() - 3286.32825) / 13.467878)) + 1):
            x = 3286.32825 + k * 13.467878; m = np.abs(t - x) < 0.04
            if m.sum() >= 3: P_(f'  table ephemeris, {nm} BTJD {x:.3f}: {-y[m].mean() * 1e3:.1f} ppt')
        for k in range(int(np.floor((t.min() - c[0]) / c[1])), int(np.ceil((t.max() - c[0]) / c[1])) + 1):
            x = c[0] + k * c[1]; m = np.abs(t - x) < 0.04
            if m.sum() >= 3: P_(f'  new clock,       {nm} BTJD {x:.3f}: {-y[m].mean() * 1e3:.1f} ppt')
    P_()
    # R360 and R552: confirmed systems whose review periods drift by 2026
    for rid, tic, P0, t0, D, cut in [('R360', 178199444, 6.548502, 2149.217954, 0.15, 15),
                                     ('R552', None, 14.172420, 1365.832813, 0.25, 40)]:
        if tic is None: tic = int(T.ephemerides().loc[rid].tic)
        sets = light(rid, tic, D); ev = []
        for nm, t, y in sets:
            for k in range(int(np.floor((t.min() - t0) / P0)) - 1, int(np.ceil((t.max() - t0) / P0)) + 2):
                for off in (0.0,):
                    g = t0 + k * P0
                    # search the 2026 drift: centre the search on the nearest local minimum within 0.6 d
                    m = (np.abs(t - g) < 0.6)
                    if m.sum() < 10 or not (t.min() + D < g < t.max() - D): continue
                    g = t[m][np.argmin(np.convolve(y[m], np.ones(5) / 5, 'same'))]
                    tc = tmid(t, y, g, D)
                    if tc is None: continue
                    mm = np.abs(t - tc) < 0.3 * D; dep = -y[mm].mean() * 1e3
                    if dep > cut: ev.append((nm, tc, dep))
        e = pd.DataFrame(ev, columns=['light', 'btjd', 'depth_ppt']).drop_duplicates('btjd')
        c, err, r, n = fit(e.btjd.values, P0)
        keep = np.abs(r) < 10
        c, err, r2, n = fit(e.btjd.values[keep], P0)
        P_(f'{rid} (TIC {tic}): {keep.sum()} eclipses ({(~keep).sum()} beyond 10 min dropped) in {sorted(set(e.light))}; '
           f'P = {c[1]:.6f} +- {err[1]:.6f} d (table {P0}), T0 = BTJD {c[0]:.4f}; rms {np.std(r2):.1f} min; the table period '
           f'puts the 2026 eclipses {(c[0] + c[1] * n.max() - (t0 + P0 * np.round((c[0] + c[1] * n.max() - t0) / P0))) * 24:.1f} h off')
    P_()
    # R1728 pixels
    cov = pd.read_csv(os.path.join(HERE, 'ffi-coverage.csv')); z = T.ephemerides().loc['R1728']
    D = float(np.clip(z.primary_duration_h / 24, 1 / 24, 1.5)); Wd = min(1.0, 0.2 * z.P) + 0.1
    for _, x in cov[cov.review_id == 'R1728'].iterrows():
        t, f, r, rc = T.cutout('R1728', x.sector, x.cam, x.ccd, x.col, x.row)
        acc = np.zeros(f.shape[:2]); oo = np.zeros(f.shape[:2]); n = 0
        for k in range(int(np.floor((t.min() - z.t0) / z.P)), int(np.ceil((t.max() - z.t0) / z.P)) + 1):
            a = np.abs(t - (z.t0 + k * z.P)); i = a < 0.4 * D; o = (a > D / 2 + 0.05) & (a < D / 2 + Wd)
            if i.sum() < 3 or o.sum() < 6: continue
            out = f[:, :, o].mean(axis=2); acc += out - f[:, :, i].mean(axis=2); oo += out; n += 1
        d, oo = acc / n, oo / n; y0, x0 = int(round(rc[0])), int(round(rc[1]))
        P_(f'R1728 sector {x.sector}: {n} eclipses; target pixel (row {y0}, col {x0}) of the 11 x 11 cutout, '
           f'at ({rc[0]:.2f}, {rc[1]:.2f}); rows {y0 - 3}..{y0 + 3}, cols {x0 - 3}..{x0 + 3}')
        P_('  out-of-eclipse image (e/s):')
        for row in oo[y0 - 3:y0 + 4, x0 - 3:x0 + 4]: P_('   ' + ' '.join(f'{v:6.0f}' for v in row))
        P_('  difference image (e/s, out minus in):')
        for row in d[y0 - 3:y0 + 4, x0 - 3:x0 + 4]: P_('   ' + ' '.join(f'{v:6.1f}' for v in row))
        j = np.unravel_index(np.argmax(np.where(r <= 4.5, d, -np.inf)), d.shape)
        P_(f'  peak of the difference image at (row {j[0]}, col {j[1]}), {np.hypot(j[0] - rc[0], j[1] - rc[1]):.2f} px from '
           f'the target; there the pixel dims by {1e3 * d[j] / oo[j]:.0f} ppt, the target pixel by {1e3 * d[y0, x0] / oo[y0, x0]:.1f} ppt')
    open(os.path.join(HERE, 'period-fixes-output.txt'), 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()
