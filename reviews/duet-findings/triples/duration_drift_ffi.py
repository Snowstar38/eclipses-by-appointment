"""Eclipse durations of the duration-drift rows measured in the TESS full-frame-image cubes, in every sector
tess-point lists through 110: one photometry (a 1.6-px aperture at each cube's WCS position, switch_ffi_2026.lc,
30-min bins) for every year, and the only light there is for sectors 99-110, which have no QLP or TESS-SPOC curves
for most of these stars.

Per sector: events on the survey's ephemeris, a common shift scanned within +-0.6 T14, then the survey's trapezoid
fit (depth, T14, centre; ingress fraction fixed at the survey's value) with 30-min smearing; the T14 error is the
larger of the formal error and the event scatter. A weighted line of T14 against time is fitted to the sectors
before 99, and carried to 99-110 as a forecast.
Run from the repository root:  python3 reviews/duet-findings/triples/duration_drift_ffi.py ROW [ROW ...]
Appends to duration-drift-ffi.csv and prints the per-row summary (kept in duration-drift-ffi-output.txt).
"""
import os, sys
import numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from tess_stars2px import tess_stars2px_function_entry as s2p
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'novelty')); sys.path.insert(0, os.path.join(HERE, '..', 'ffi-pixels'))
import duration_drift_survey as dds, duration_drift_vet as vet, switch_ffi_2026 as sf, ffi_wcs as FW

CSV = os.path.join(HERE, f'duration-drift{dds.SFX}-ffi.csv')


def measure(rid, s, ra, dec, P, T0, T14, f12, D0):
    loc = FW.locate(s, ra, dec)
    if not loc: return None
    cam, ccd, col, row = loc[0]
    if not (6 <= row <= 2071 and 6 <= col <= 2129): return None
    x = sf.lc(s, cam, ccd, col, row)
    if x is None: return None
    t, y = x; f = 1 + y; cad = 30 / 1440
    evs = dds.events(t, f, P, T0, T14 * 1.6)
    if not evs: return None
    s0 = vet.shift_scan(evs, T14); evs = dds.events(t, f, P, T0 + s0, T14)
    if not evs: return None
    p, e = dds.fit(evs, cad, D0, T14, f12)
    if not np.all(np.isfinite(e)) or p[0] < 3 * e[0]: return None
    eT = e[1]
    if len(evs) > 2:
        o = []
        for v in evs:
            try: o.append(dds.fit([v], cad, p[0], p[1], f12)[0][1])
            except Exception: pass
        if len(o) > 2: eT = max(eT, np.std(o, ddof=1) / np.sqrt(len(o)))
    return dict(row_id=rid, sector=s, btjd=round(float(np.mean(t)), 2), n_events=len(evs), depth_ppt=round(p[0] * 1e3, 3),
                depth_err=round(e[0] * 1e3, 3), T14_h=round(p[1] * 24, 4), T14_err_h=round(eT * 24, 4))


def main():
    cat = pd.read_csv('catalogue/systems-table.csv')
    sw = pd.read_csv(os.path.join(HERE, 'switch-search-sectors.csv')); dr = pd.read_csv(os.path.join(HERE, f'duration-drift{dds.SFX}-sectors.csv'))
    done = set()
    if os.path.exists(CSV):
        d = pd.read_csv(CSV); done = set(zip(d.row_id, d.sector))
    J = []
    for rid in sys.argv[1:]:
        c = cat[cat.row_id == rid].iloc[0]; g = sw[sw.row_id == rid]; d = dr[dr.row_id == rid]
        P, T0 = float(g.P_fit.iloc[0]), float(g.T0.iloc[0]); f12 = float(d.f12.iloc[0])
        T14 = float(np.median(d.T14_h)) / 24; D0 = float(np.median(d.depth_ppt)) / 1e3
        o = s2p(int(c.tic), c.ra_deg, c.dec_deg)
        for s in sorted(set(int(x) for x in o[3] if 0 < x <= 110)):
            if (rid, s) not in done: J.append((rid, s, c.ra_deg, c.dec_deg, P, T0, T14, f12, D0))

    def run(j):
        try: return measure(*j)
        except Exception as e: print('fail', j[0], j[1], e, flush=True)
    with ThreadPoolExecutor(6) as ex:
        for o in ex.map(run, J):
            if o: pd.DataFrame([o]).to_csv(CSV, mode='a', header=not os.path.exists(CSV), index=False)
    d = pd.read_csv(CSV)
    for rid in sys.argv[1:]:
        g = d[d.row_id == rid].sort_values('sector')
        print(f'{rid}:')
        for _, r in g.iterrows():
            print(f'   s{r.sector:3d} n={r.n_events:2d} depth {r.depth_ppt:7.1f} +- {r.depth_err:5.1f}  T14 {r.T14_h:6.3f} +- {r.T14_err_h:.3f} h')
        old = g[g.sector < 99]; new = g[g.sector >= 99]
        L = vet.line(old) if old.sector.nunique() >= 2 else None
        if L is None: print('   fewer than two sectors before 99'); continue
        c, C, chi = L
        print(f'   sectors before 99: {c[1]*60:+.2f} +- {np.sqrt(C[1,1])*60:.2f} min/yr (chi2 {chi:.1f} for {len(old)-2})')
        if len(new):
            yr = (new.btjd - 3000) / 365.25; pred = c[0] + c[1] * yr; pe = np.sqrt(C[0, 0] + 2 * yr * C[0, 1] + yr**2 * C[1, 1])
            mu = np.average(old.T14_h, weights=1 / old.T14_err_h**2)
            for (_, r), pr, pp in zip(new.iterrows(), pred, pe):
                print(f'   s{r.sector}: forecast {pr:.3f} +- {pp:.3f} h, measured {r.T14_h:.3f} +- {r.T14_err_h:.3f} '
                      f'({(r.T14_h-pr)/np.hypot(pp, r.T14_err_h):+.1f} sigma; against the pre-99 mean {mu:.3f}: {(r.T14_h-mu)/r.T14_err_h:+.1f} sigma)')
            A = g; L2 = vet.line(A); print(f'   all sectors: {L2[0][1]*60:+.2f} +- {np.sqrt(L2[1][1,1])*60:.2f} min/yr (chi2 {L2[2]:.1f} for {len(A)-2})')


if __name__ == '__main__':
    main()
