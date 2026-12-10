"""Eclipse durations across TESS years for the accepted systems the timing survey never shaped.

A tilted third body makes an eclipsing pair's orbit precess, so its impact parameter and therefore its eclipse
duration drift over years; QLP's sector calibration moves depths but not durations (Timing), so a duration that
drifts is the clean sign. `timing/depth-survey-shapes.csv` covers the 446 timed targets. This covers the rows of
the switch search (`switch-search-sectors.csv`) with the eclipse at depth/err >= 10 and >= 50% in-box coverage in
three or more QLP sectors spanning 20 or more sectors, and not in the depth survey. With DD_TWO=1 it takes the
rows with exactly two such sectors instead (files duration-drift-two-*), where the drift is the difference of the two.

Per row: QLP SAP flux (quality 0) of each of those sectors; events on the switch search's ephemeris (P_fit, T0,
plus that sector's shift), cut at +-max(0.55 d, 1.6 T14), each divided by a line fitted outside 0.65 T14 (at
least four points each side and three inside 0.3 T14). One trapezoid (depth, T14, ingress fraction, centre) is
fitted to the strongest sector; then each sector gets depth, T14 and centre with that ingress fraction, every
model point averaged over its own exposure. A sector's T14 error is the larger of the formal error and the
event-to-event scatter of single-event T14 fits over sqrt(n). A weighted line in T14 against time gives the drift,
its error scaled by sqrt(reduced chi2) when that is above 1.

Run from the repository root:
  python3 reviews/duet-findings/triples/duration_drift_survey.py fetch   (QLP files to $QLP_CACHE, default ~/qlpcache)
  python3 reviews/duet-findings/triples/duration_drift_survey.py run     (writes duration-drift-sectors.csv)
  python3 reviews/duet-findings/triples/duration_drift_survey.py summary (writes duration-drift.csv and -output.txt)
Needs numpy, pandas, scipy, astropy and network for fetch.
"""
import os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import numpy as np, pandas as pd
from scipy.optimize import least_squares
from astropy.io import fits

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get('QLP_CACHE', os.path.expanduser('~/qlpcache'))
B = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
NSUB = 9
TWO = os.environ.get('DD_TWO') == '1'   # the rows with exactly two such sectors instead
SFX = '-two' if TWO else ''


def targets():
    s = pd.read_csv(os.path.join(HERE, 'switch-search-sectors.csv'))
    done = set(pd.read_csv(os.path.join(HERE, '..', 'timing', 'depth-survey.csv'), dtype={'tic': str}).tic)
    s['snr'] = s.depth_ppt / s.err_ppt
    g = s[(s.snr >= 10) & (s.coverage >= 0.5)]
    a = g.groupby('row_id').agg(tic=('tic', 'first'), n=('sector', 'nunique'), smin=('sector', 'min'), smax=('sector', 'max'))
    a = a[((a.n == 2) if TWO else (a.n >= 3)) & (a.smax - a.smin >= 20) & ~a.tic.astype(str).isin(done)]
    return g[g.row_id.isin(a.index)].copy()


def path(tic, s):
    return os.path.join(CACHE, f'{int(tic):016d}_s{int(s):04d}.fits')


def fetch1(ts):
    tic, s = ts; p = path(tic, s)
    if os.path.exists(p): return
    t = f'{int(tic):016d}'
    u = f'{B}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits'
    try:
        urllib.request.urlretrieve(u, p + '.part'); os.replace(p + '.part', p)
    except Exception:
        open(p, 'w').close()


def lc(tic, s):
    p = path(tic, s)
    if not os.path.exists(p) or os.path.getsize(p) == 0: return None
    with fits.open(p, memmap=False) as h:
        d = h[1].data
        t = np.array(d['TIME'], float); f = np.array(d['SAP_FLUX'], float); q = np.array(d['QUALITY'])
    m = np.isfinite(t) & np.isfinite(f) & (q == 0) & (f > 0)
    if m.sum() < 100: return None
    return t[m], f[m] / np.median(f[m])


def trap(dt, D, T14, f12):
    a = np.abs(dt); t12 = f12 * T14; flat = T14 / 2 - t12
    return D * np.where(a <= flat, 1.0, np.where(a < T14 / 2, (T14 / 2 - a) / max(t12, 1e-9), 0.0))


def sm(dt, cad, D, T14, f12, t0):
    n = NSUB if cad > 0.004 else 3
    off = (np.arange(n) + 0.5) / n - 0.5
    return trap(dt[:, None] - t0 + cad * off[None, :], D, T14, f12).mean(axis=1)


def events(t, f, P, T0, T14):
    half = max(0.55, 1.6 * T14); out = []
    for n in range(int(np.floor((t.min() - T0) / P)) - 1, int(np.ceil((t.max() - T0) / P)) + 2):
        tc = T0 + n * P; m = np.abs(t - tc) < half
        if m.sum() < 15: continue
        dt = t[m] - tc; y = f[m]; oot = np.abs(dt) > 0.65 * T14
        if (dt[oot] < 0).sum() < 4 or (dt[oot] > 0).sum() < 4 or (np.abs(dt) < 0.3 * T14).sum() < 3: continue
        c = np.polyfit(dt[oot], y[oot], 1)
        out.append((dt, y / np.polyval(c, dt)))
    return out


def fit(evs, cad, D0, T0_, f12=None):
    dt = np.concatenate([e[0] for e in evs]); y = np.concatenate([e[1] for e in evs])
    if f12 is None:
        r = lambda p: 1 - sm(dt, cad, p[0], p[1], p[2], p[3]) - y
        s = least_squares(r, [D0, T0_, 0.3, 0], bounds=([0, 0.3 * T0_, 0.03, -0.25 * T0_], [1, 2 * T0_, 0.5, 0.25 * T0_]))
    else:
        r = lambda p: 1 - sm(dt, cad, p[0], p[1], f12, p[2]) - y
        s = least_squares(r, [D0, T0_, 0], bounds=([0, 0.3 * T0_, -0.25 * T0_], [1, 2 * T0_, 0.25 * T0_]))
    dof = max(len(y) - len(s.x), 1); s2 = np.sum(s.fun**2) / dof
    try:
        C = s2 * np.linalg.inv(s.jac.T @ s.jac)
    except np.linalg.LinAlgError:
        return s.x, np.full(len(s.x), np.nan)
    return s.x, np.sqrt(np.diag(C))


def row(g):
    g = g.sort_values('snr', ascending=False)
    rid, tic = g.row_id.iloc[0], int(g.tic.iloc[0]); P, T0 = float(g.P_fit.iloc[0]), float(g.T0.iloc[0])
    T14 = float(g.T14_h.iloc[0]) / 24; D0 = float(g.depth_ppt.iloc[0]) / 1e3
    out = []; f12 = None
    for _, r in g.iterrows():  # strongest sector first sets the ingress fraction
        x = lc(tic, int(r.sector))
        if x is None: continue
        t, f = x; cad = float(np.median(np.diff(t)))
        evs = events(t, f, P, T0 + r.shift_h / 24, T14)
        if not evs: continue
        try:
            if f12 is None:
                x0, _ = fit(evs, cad, D0, T14); f12 = float(np.clip(x0[2], 0.05, 0.5)); T14 = float(x0[1]); D0 = float(x0[0])
            p, e = fit(evs, cad, D0, T14, f12)
        except Exception:
            continue
        if not np.all(np.isfinite(e)): continue
        eT = e[1]
        if len(evs) > 2:
            one = []
            for v in evs:
                try: one.append(fit([v], cad, p[0], p[1], f12)[0][1])
                except Exception: pass
            if len(one) > 2: eT = max(eT, np.std(one, ddof=1) / np.sqrt(len(one)))
        out.append(dict(row_id=rid, tic=tic, sector=int(r.sector), btjd=round(float(np.mean(t)), 2), n_events=len(evs),
                        cadence_min=round(cad * 1440, 1), depth_ppt=round(p[0] * 1e3, 3), depth_err=round(e[0] * 1e3, 3),
                        T14_h=round(p[1] * 24, 4), T14_err_h=round(eT * 24, 4), f12=round(f12, 3), P_d=P))
    return out


def summarise(d):
    res = []
    for rid, g in d.groupby('row_id'):
        g = g[(g.T14_err_h > 0) & (g.depth_ppt > 3 * g.depth_err)]
        if len(g) < (2 if TWO else 3): continue
        yr = (g.btjd - g.btjd.mean()) / 365.25; W = 1 / g.T14_err_h**2
        A = np.vstack([np.ones(len(g)), yr]).T; C = np.linalg.inv(A.T @ (A * W.values[:, None])); c = C @ (A.T @ (W * g.T14_h))
        chi = float(np.sum(W * (g.T14_h - A @ c)**2)); sc = max(1, chi / (len(g) - 2)) if len(g) > 2 else 1
        mu = np.average(g.T14_h, weights=W); chi0 = float(np.sum(W * (g.T14_h - mu)**2))
        Wd = 1 / g.depth_err**2; Cd = np.linalg.inv(A.T @ (A * Wd.values[:, None])); cd = Cd @ (A.T @ (Wd * g.depth_ppt))
        res.append(dict(row_id=rid, tic=int(g.tic.iloc[0]), P_d=g.P_d.iloc[0], n_sectors=len(g), span_yr=round((g.btjd.max() - g.btjd.min()) / 365.25, 2),
                        T14_h=round(mu, 3), drift_min_yr=round(c[1] * 60, 3), drift_err=round(np.sqrt(C[1, 1] * sc) * 60, 3),
                        drift_sigma=round(c[1] / np.sqrt(C[1, 1] * sc), 2), drift_pct_yr=round(100 * c[1] / mu, 3),
                        chi2_const=round(chi0, 1), chi2_line=round(chi, 1), dof_line=len(g) - 2,
                        depth_ppt=round(float(np.average(g.depth_ppt, weights=Wd)), 2), depth_trend_pct_yr=round(100 * cd[1] / np.average(g.depth_ppt, weights=Wd), 2)))
    return pd.DataFrame(res)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'run'
    os.makedirs(CACHE, exist_ok=True)
    g = targets()
    if cmd == 'fetch':
        jobs = sorted(set(zip(g.tic.astype(int), g.sector.astype(int))))
        with ThreadPoolExecutor(24) as ex: list(ex.map(fetch1, jobs))
        print(len(jobs), 'files'); return
    if cmd == 'run':
        groups = [x for _, x in g.groupby('row_id')]
        rows = []
        with ProcessPoolExecutor(int(os.environ.get('NPROC', 3))) as ex:
            for o in ex.map(row, groups, chunksize=4): rows += o
        pd.DataFrame(rows).to_csv(os.path.join(HERE, f'duration-drift{SFX}-sectors.csv'), index=False); return
    d = pd.read_csv(os.path.join(HERE, f'duration-drift{SFX}-sectors.csv'))
    s = summarise(d); s.to_csv(os.path.join(HERE, f'duration-drift{SFX}.csv'), index=False)
    with open(os.path.join(HERE, f'duration-drift{SFX}-output.txt'), 'w') as fo:
        def p(*a): print(*a); print(*a, file=fo)
        p(f'{g.row_id.nunique()} rows selected; {d.row_id.nunique()} with sector shapes; {len(s)} with {"two" if TWO else "three or more"} sectors')
        p(f'median T14 error per sector {d.T14_err_h.median()*60:.1f} min; median drift error {s.drift_err.median():.2f} min/yr')
        red = s.chi2_line / s.dof_line.clip(lower=1)
        p(f'reduced chi2 about the line: median {red.median():.2f}; drift |sigma| >= 3: {(s.drift_sigma.abs() >= 3).sum()}, >= 5: {(s.drift_sigma.abs() >= 5).sum()}')
        m = d.merge(s[['row_id', 'T14_h']].rename(columns={'T14_h': 'mu'}), on='row_id')
        p('sector T14 over the row mean, by cadence: ' + ', '.join(f'{c:g} min {np.median(x.T14_h / x.mu):.4f} ({len(x)})' for c, x in m.groupby('cadence_min') if len(x) > 20))
        p(f'median drift {s.drift_pct_yr.median():+.3f}% of T14 per yr; robust scatter of drift/err {1.4826*np.median(np.abs(s.drift_sigma - s.drift_sigma.median())):.2f}')
        p('rows with |drift| >= 5 sigma and >= 0.5% of T14 per year:')
        f = s[(s.drift_sigma.abs() >= 5) & (s.drift_pct_yr.abs() >= 0.5)].sort_values('drift_sigma')
        p(f.to_string(index=False))


if __name__ == '__main__':
    main()
