"""Measured drift of the primary-to-secondary eclipse interval for the A systems at the top of the apsidal forecast
(apsidal-forecast.csv), from primary and secondary eclipse times in every TESS sector on MAST's public bucket
(the timing machinery of ruwe_all_sectors.py; secondaries fitted when the stacked secondary has S/N >= 30).
For each sector with both kinds, (secondary O-C) - (primary O-C) is the shift of the secondary within the orbit;
a weighted linear fit of that shift against time (scatter term added until reduced chi-square is 1) gives
P_sec - P_prim = slope x P (the shift grows by P_sec - P_prim each cycle). Compared with the forecast's
interval change over 2019.5-2028.5 (GR plus tides; GR alone). Needs numpy, pandas, astropy. Run from the
repository root; prints to timing/apsidal-measure-output.txt, writes timing/apsidal-measure.csv."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruwe_all_sectors as R

F = 'reviews/duet-findings/timing/apsidal-forecast.csv'
ACC = 'accepted-systems.csv'
IDS = sys.argv[1:] or ['A154', 'A151', 'A44', 'A61', 'A147', 'A83', 'A47', 'A78', 'A121', 'A29']


def occultation(tic, P, t0, D, guess, half=0.07):
    """stacked box depth of a weak occultation near phase `guess` (primary and that region masked when flattening),
    for all data and per TESS year"""
    lcs = {}
    for k in R.keys(tic):
        sct, p = R.sector(k), R.product(k)
        if sct not in lcs or ['spoc', 'tess-spoc', 'qlp'].index(p) < ['spoc', 'tess-spoc', 'qlp'].index(lcs[sct][0]):
            lcs[sct] = (p, k)
    T, Y, PH = [], [], []
    for sct, (p, k) in lcs.items():
        r = R.load(k)
        if r is None:
            continue
        t, fl = r; ph = ((t - t0) / P) % 1
        keep = (np.abs((ph + 0.5) % 1 - 0.5) > 0.8 * D / P) & (np.abs(ph - guess) > half)
        base = np.array([np.median(fl[keep & (np.abs(t - x) < 0.75)]) for x in t])
        T.append(t); Y.append(fl / base - 1); PH.append(ph)
    T, Y, PH = map(np.concatenate, (T, Y, PH)); ww = D / P

    def depth(m, c):
        inn = m & (np.abs(PH - c) < ww / 2); out = m & (np.abs(PH - c) > ww / 2) & (np.abs(PH - c) < 1.5 * ww)
        return np.mean(Y[out]) - np.mean(Y[inn]), np.std(Y[m]) / np.sqrt(max(inn.sum(), 1))
    allm = np.ones_like(T, bool); g = np.arange(guess - half + ww, guess + half - ww, 0.002)
    d = [depth(allm, c)[0] for c in g]; c = g[int(np.argmax(d))]; d0, e0 = depth(allm, c)
    yrs = np.floor((T - 1325.3) / 365.25).astype(int) + 1
    per = [(y, *depth(yrs == y, c)) for y in np.unique(yrs)]
    return c, d0, e0, per


def main():
    f = pd.read_csv(F).set_index('review_id'); acc = pd.read_csv(ACC).set_index('review_id')
    L, rows = [], []
    for rid in IDS:
        P0 = float(f.loc[rid, 'P_d']); tic = int(acc.loc[rid, 'tic'])
        ev, eph = R.run(rid, tic, P0, sec_min=30, durs=(0.04, 0.06, 0.1, 0.15, 0.22, 0.3))
        if ev is None:
            L.append(f'{rid}: no light curves'); print(L[-1]); continue
        sm = R.sector_means(ev)
        pr = sm[sm.kind == 'pri'].set_index('sector'); se = sm[sm.kind == 'sec'].set_index('sector')
        both = pr.index.intersection(se.index)
        fc = f.loc[rid]
        head = (f"{rid} TIC {tic}: P {eph['P']:.7f} d, secondary at {eph['sec_phase']:.4f} (S/N {eph['sec_snr']:.0f}); "
                f"forecast interval change 2019.5-2028.5 {fc.interval_change_2019_2028_min:.1f} min ({fc.range_k2_min}; GR alone {fc.gr_only_min:.1f})")
        if len(both) < 3:
            L.append(head + f"; only {len(both)} sectors with both eclipses"); print(L[-1])
            if rid == 'A154':                                    # occultation at phase 0.580 (catalogue)
                c, d0, e0, per = occultation(tic, eph['P'], eph['t0'], eph['D'], 0.58)
                L.append(f"   stacked occultation: phase {c:.3f}, {d0 * 1e3:.2f} ± {e0 * 1e3:.2f} ppt (S/N {d0 / e0:.1f}); by TESS year: " +
                         ', '.join(f"year {y} {d * 1e3:.2f} ± {er * 1e3:.2f}" for y, d, er in per)); print(L[-1])
            continue
        t = pr.loc[both, 'btjd'].values; d = (se.loc[both, 'oc_min'] - pr.loc[both, 'oc_min']).values
        e = np.hypot(se.loc[both, 'err_min'].values, pr.loc[both, 'err_min'].values)
        def fit(jit):
            w = 1 / (e ** 2 + jit ** 2); A = np.vstack([np.ones_like(t), (t - t.mean()) / 365.25]).T
            C = np.linalg.inv(A.T @ (A * w[:, None])); c = C @ (A.T @ (w * d))
            return c, np.sqrt(np.diag(C)), float(np.sum(w * (d - A @ c) ** 2))
        jit = 0.0; c, ce, chi = fit(0)
        if chi > len(t) - 2:
            lo, hi = 0.0, 60.0
            for _ in range(60):
                jit = 0.5 * (lo + hi); lo, hi = (jit, hi) if fit(jit)[2] > len(t) - 2 else (lo, jit)
            c, ce, chi = fit(jit)
        slope, se_ = c[1], ce[1]                                  # min per year
        per_cycle = slope * 60 * eph['P'] / 365.25                 # s per cycle of the shift
        pred = fc.interval_change_2019_2028_min / 9.0; lo_hi = [float(x) / 9.0 for x in str(fc.range_k2_min).split('-')]
        L.append(head)
        L.append(f"   secondary minus primary by sector (min): " + ', '.join(f"s{s} {x:+.2f}±{y:.2f}" for s, x, y in zip(both, d, e)))
        L.append(f"   drift {slope:+.3f} ± {se_:.3f} min/yr (scatter term {jit:.2f} min, {len(t)} sectors over {np.ptp(t) / 365.25:.1f} yr), "
                 f"{per_cycle:+.3f} s per cycle; forecast |{pred:.2f}| min/yr ({lo_hi[0]:.2f}-{lo_hi[1]:.2f}), GR alone {fc.gr_only_min / 9:.2f}")
        for x in L[-3:]:
            print(x)
        sys.stdout.flush()
        rows.append(dict(review_id=rid, tic=tic, P_d=round(eph['P'], 8), sec_phase=round(eph['sec_phase'], 4), n_sectors=len(t),
                         span_yr=round(np.ptp(t) / 365.25, 2), drift_min_per_yr=round(slope, 4), drift_err=round(se_, 4), scatter_min=round(jit, 3),
                         forecast_min_per_yr=round(pred, 3), forecast_lo=round(lo_hi[0], 3), forecast_hi=round(lo_hi[1], 3),
                         gr_only_min_per_yr=round(fc.gr_only_min / 9, 3)))
    if not sys.argv[1:]:
        pd.DataFrame(rows).to_csv('reviews/duet-findings/timing/apsidal-measure.csv', index=False)
        open('reviews/duet-findings/timing/apsidal-measure-output.txt', 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()
