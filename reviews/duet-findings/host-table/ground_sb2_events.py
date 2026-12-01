"""The eight ground-survey spectroscopic-binary hosts R1825-R1832: individual TESS eclipse times, depths and
durations, a secondary search at the tested period, alternate-eclipse comparison at twice it, and the TIC stellar
parameters that the light-curve headers carry (TEFF, RADIUS, LOGG).
Light curves: SPOC 2-min, TESS-SPOC and QLP from MAST's public AWS bucket (timing/ruwe_all_sectors.py's lister and
loader). One product per sector (SPOC > TESS-SPOC > QLP). QLP times from sectors 14-15 and 100 on are flagged
(non-barycentric clock, timing/time_offsets.py) and left out of the ephemerides but kept for depths and durations.
Each eclipse: a trapezoid (centre, depth, total duration T14, ingress) times a linear local baseline, fitted to
+-1.5 T14 around it; errors from the Jacobian scaled by the residual scatter, at least the cadence / sqrt(points in
ingress and egress). Writes ground-sb2-events.csv and ground-sb2-summary.csv; print to ground-sb2-events-output.txt.
Run from the repository root:  python3 reviews/duet-findings/host-table/ground_sb2_events.py   (numpy, scipy, astropy, pandas)
"""
import os, sys, numpy as np, pandas as pd
from astropy.io import fits
from scipy.optimize import least_squares
sys.path.insert(0, 'reviews/duet-findings/timing')
import ruwe_all_sectors as RA

OUT = 'reviews/duet-findings/host-table/'
H = pd.read_csv('reviews/2026-11-24-expanded-search/host-stars.csv')
H = H[H.review_id.astype(str).str.match(r'R18(2[5-9]|3[0-2])$')].set_index('review_id')
BAD_QLP = lambda s: s in (14, 15) or s >= 100
RANK = {'spoc': 0, 'tess-spoc': 1, 'qlp': 2}


def header(k):
    h = fits.open(os.path.join(RA.CACHE, k.split('/')[-1]))[0].header
    g = lambda x: float(h[x]) if x in h and h[x] not in (None, '') else np.nan
    return g('TEFF'), g('RADIUS'), g('LOGG'), g('TESSMAG')


def trap(p, t):
    c, d, D, g, a, b = p
    x = np.abs(t - c); g = np.clip(g, 1e-4, D / 2)
    f = np.where(x <= D / 2 - g, 1.0, np.where(x >= D / 2, 0.0, (D / 2 - x) / g))
    return (a + b * (t - c)) * (1 - d * f)


def fit(t, y, tc, D0, d0):
    w = np.abs(t - tc) < max(1.5 * D0, 0.4); t, y = t[w], y[w]
    if np.sum(np.abs(t - tc) < D0 / 2) < 5 or np.sum(np.abs(t - tc) > D0 / 2 + 0.02) < 10: return None
    if t.min() > tc - D0 / 2 or t.max() < tc + D0 / 2: return None
    lo = [tc - D0 / 2, 0, 0.3 * D0, 1e-3, 0.8, -1]; hi = [tc + D0 / 2, 0.9, 2.5 * D0, 1.25 * D0, 1.2, 1]
    best = None
    for c0 in tc + np.linspace(-0.3, 0.3, 7) * D0:
        r = least_squares(lambda p: trap(p, t) - y, [c0, d0, D0, 0.25 * D0, 1, 0], bounds=(lo, hi))
        if best is None or r.cost < best.cost: best = r
    p = best.x; res = y - trap(p, t); s = np.std(res)
    cov = np.linalg.pinv(best.jac.T @ best.jac) * s**2
    cad = np.median(np.diff(t)); nin = max(1, np.sum(np.abs(np.abs(t - p[0]) - (p[2] / 2 - p[3] / 2)) < p[3] / 2))
    e = max(np.sqrt(cov[0, 0]), cad / np.sqrt(nin) / 2)
    edge = (p[0] - p[2] / 2 < t.min() + cad) or (p[0] + p[2] / 2 > t.max() - cad)
    gap = np.max(np.diff(t[np.abs(t - p[0]) < p[2] / 2 + 0.01])) if np.sum(np.abs(t - p[0]) < p[2] / 2) > 2 else 1
    return dict(btjd=p[0], err_d=e, depth=p[1], T14_h=p[2] * 24, ingress_h=p[3] * 24, rms=s,
                snr=p[1] / s * np.sqrt(np.sum(np.abs(t - p[0]) < p[2] / 2)), ok=not edge and gap < 0.3 * p[2])


def secondary_scan(lcs, P, t0, D, nph=400):
    """box depth (mean deficit) at each phase, primaries masked; returns phase grid, depth, error"""
    T = np.concatenate([x[0] for x in lcs]); Y = np.concatenate([x[1] for x in lcs]) - 1
    ph = ((T - t0) / P) % 1
    keep = np.minimum(ph, 1 - ph) > 0.75 * D / P
    T, Y, ph = T[keep], Y[keep], ph[keep]
    grid = np.linspace(0, 1, nph, endpoint=False); dep, err = np.full(nph, np.nan), np.full(nph, np.nan)
    sd = 1.4826 * np.median(np.abs(Y - np.median(Y)))
    for i, g in enumerate(grid):
        d = np.abs(((ph - g + 0.5) % 1) - 0.5) * P
        inn = d < D / 2 * 0.6; out = (d > D) & (d < 3 * D)
        if inn.sum() > 10 and out.sum() > 20:
            dep[i] = np.median(Y[out]) - np.mean(Y[inn]); err[i] = sd / np.sqrt(inn.sum()) * 1.25
    return grid, dep, err


if __name__ == '__main__':
    rows, summ = [], []
    for rid, h in H.iterrows():
        tic, P, t0 = int(h.tic), float(h.period_days), float(h.epoch_btjd)
        unresolved = 'unresolved' in str(h.period_status)
        ks = RA.keys(tic)
        by = {}
        for k in ks:
            s = RA.sector(k); pr = RA.product(k)
            if s not in by or RANK[pr] < RANK[by[s][1]]: by[s] = (k, pr)
        lcs, hdr = [], (np.nan,) * 4
        for s in sorted(by):
            k, pr = by[s]; L = RA.load(k)
            if L is None: continue
            if np.isnan(hdr[0]): hdr = header(k)
            lcs.append((L[0], L[1], s, pr))
        # starting width from depth-weighted fold: use 0.25 d per (P/10 d)^(1/3) as a first guess, then the median fit
        D0 = 0.2 * (P / 10)**(1 / 3); d0 = float(h.depth_ppt) / 1e3
        # half-period events too for R1831 (its catalogued 9.27 d fold pairs alternate events 4.63 d apart)
        step = P / 2 if rid == 'R1831' else P
        ev = []
        for pas in range(2):
            ev = []
            for t, y, s, pr in lcs:
                for n in range(int(np.floor((t.min() - t0) / step)) - 1, int(np.ceil((t.max() - t0) / step)) + 2):
                    tc = t0 + n * step
                    if not (t.min() - D0 < tc < t.max() + D0): continue
                    r = fit(t, y, tc, D0, d0)
                    if r is None or r['snr'] < 7: continue
                    r.update(review_id=rid, tic=tic, sector=s, product=pr, cycle=n, ok=r['ok'] and not (pr == 'qlp' and BAD_QLP(s)))
                    ev.append(r)
            if not ev: break
            D0 = np.median([e['T14_h'] for e in ev]) / 24; d0 = np.median([e['depth'] for e in ev])
            # refine the ephemeris on clean events
            q = [e for e in ev if e['ok']]
            if len(q) >= 3:
                n = np.array([e['cycle'] for e in q], float); tt = np.array([e['btjd'] for e in q]); w = 1 / np.array([e['err_d'] for e in q])**2
                A = np.vstack([np.ones_like(n), n]).T; c = np.linalg.solve(A.T @ (A * w[:, None]), A.T @ (w * tt)); t0, step = c[0], c[1]
        rows += ev
        q = [e for e in ev if e['ok']]
        n = np.array([e['cycle'] for e in q], float); tt = np.array([e['btjd'] for e in q]); ee = np.array([e['err_d'] for e in q])
        w = 1 / ee**2; A = np.vstack([np.ones_like(n), n]).T
        C = np.linalg.inv(A.T @ (A * w[:, None])); c = C @ (A.T @ (w * tt)); res = tt - A @ c; chi = float(np.sum(w * res**2))
        dof = max(1, len(tt) - 2); sc = max(1, np.sqrt(chi / dof))
        Pev = c[1]; Ptest = Pev if rid != 'R1831' else 2 * Pev
        # alternate events at twice the tested period (for R1831: at 2 x 4.63 = the catalogued 9.27 d, and at 4 x)
        par = np.array([e['cycle'] for e in ev]) % 2
        dp = np.array([e['depth'] for e in ev]); du = np.array([e['T14_h'] for e in ev])
        def ms(x): return (np.mean(x), np.std(x, ddof=1) / np.sqrt(len(x)) if len(x) > 1 else np.nan)
        (d_e, sd_e), (d_o, sd_o) = ms(dp[par == 0]), ms(dp[par == 1])
        (u_e, su_e), (u_o, su_o) = ms(du[par == 0]), ms(du[par == 1])
        # secondary at the event period, all phases
        g, sdep, serr = secondary_scan([(x[0], x[1]) for x in lcs], Pev, c[0], np.median(du) / 24)
        okp = np.isfinite(sdep); i = np.nanargmax(sdep / serr)
        i05 = np.argmin(np.abs(g - 0.5))
        teff, rad, logg, tmag = hdr
        mass = 10**logg * 1e-2 * (rad * 6.957e8)**2 / 6.674e-11 / 1.989e30 if np.isfinite(logg) and np.isfinite(rad) else np.nan
        print(f'\n{rid} TIC {tic} ({h.period_status}): sectors {sorted(by)}; Tmag {tmag:.2f}, TIC Teff {teff:.0f} K, R {rad:.2f} Rsun, logg {logg:.2f} -> M {mass:.2f} Msun')
        print(f'  {len(ev)} events fitted ({len(q)} clean for timing); event period {Pev:.6f} +- {np.sqrt(C[1,1])*sc:.6f} d, T0 {c[0]:.5f}; chi2 {chi:.1f} for {dof} (O-C rms {np.std(res)*1440:.1f} min)')
        print(f'  depth {np.median(dp)*1e3:.1f} ppt, T14 {np.median(du):.2f} h; alternate events: even {d_e*1e3:.1f} +- {sd_e*1e3:.1f} ppt / {u_e:.2f} +- {su_e:.2f} h, '
              f'odd {d_o*1e3:.1f} +- {sd_o*1e3:.1f} ppt / {u_o:.2f} +- {su_o:.2f} h')
        print(f'  secondary scan at the event period: deepest {sdep[i]*1e3:.2f} +- {serr[i]*1e3:.2f} ppt at phase {g[i]:.3f} (S/N {sdep[i]/serr[i]:.1f}); at phase 0.5 {sdep[i05]*1e3:.2f} +- {serr[i05]*1e3:.2f} ppt')
        summ.append(dict(review_id=rid, tic=tic, period_status=h.period_status, sectors='|'.join(map(str, sorted(by))), teff=teff, rad=rad, logg=logg, mass=round(mass, 3),
                         event_period_d=round(Pev, 7), event_period_err_d=round(np.sqrt(C[1, 1]) * sc, 7), T0_btjd=round(c[0], 5), n_events=len(ev), n_clean=len(q),
                         chi2=round(chi, 1), dof=dof, depth_ppt=round(np.median(dp) * 1e3, 2), T14_h=round(np.median(du), 3),
                         depth_even_ppt=round(d_e * 1e3, 2), depth_odd_ppt=round(d_o * 1e3, 2), depth_alt_err_ppt=round(np.hypot(sd_e, sd_o) * 1e3, 2),
                         T14_even_h=round(u_e, 3), T14_odd_h=round(u_o, 3), T14_alt_err_h=round(np.hypot(su_e, su_o), 3),
                         sec_best_phase=round(g[i], 3), sec_best_ppt=round(sdep[i] * 1e3, 3), sec_best_snr=round(sdep[i] / serr[i], 1),
                         sec_05_ppt=round(sdep[i05] * 1e3, 3), sec_05_err_ppt=round(serr[i05] * 1e3, 3)))
    E = pd.DataFrame(rows)
    E['btjd'] = E.btjd.round(5); E['err_d'] = E.err_d.round(5); E['depth_ppt'] = (E.depth * 1e3).round(2)
    E['T14_h'] = E.T14_h.round(3); E['ingress_h'] = E.ingress_h.round(3); E['snr'] = E.snr.round(1)
    E[['review_id', 'tic', 'sector', 'product', 'cycle', 'btjd', 'err_d', 'depth_ppt', 'T14_h', 'ingress_h', 'snr', 'ok']].to_csv(OUT + 'ground-sb2-events.csv', index=False)
    pd.DataFrame(summ).to_csv(OUT + 'ground-sb2-summary.csv', index=False)
