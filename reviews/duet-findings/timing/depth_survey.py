"""Eclipse depth changes between TESS sectors, for every target with timed primaries (`etv-events.csv`).

A tilted third body makes an eclipsing pair's orbit precess about the outer orbit's axis, so its inclination
and eclipse depth drift over years (nodal precession). This measures the primary depth in each sector on the
same QLP SAP windows the timing survey used, with the cadence handled explicitly (TESS moved from 30-min to
10-min to 200-s full frames, in step with time, so a smeared template would fake a trend).

For each target:
  1. each event is centred on its own fitted mid-time (`etv-events.csv`) and its baseline is a line fitted
     outside 0.65 x the eclipse duration;
  2. one trapezoid (depth, T14, ingress fraction) is fitted to all events, every model point averaged over its
     own exposure (15 sub-samples);
  3. each event's depth is fitted linearly with that shape (offset, slope, depth), smeared to its cadence;
  4. per-sector depth = weighted mean of its events; its error is the larger of the propagated error and the
     scatter of that sector's events about their mean (calibrated: no slow term changes depth inside 27 d).
Statistics per target: chi2 of the sector means about a constant, the largest fractional departure, and a
weighted linear trend in depth against time (per cent of the mean depth per year) with its significance.
Run from the repository root:  python3 reviews/duet-findings/timing/depth_survey.py  [--shapes]
Writes depth-survey-sectors.csv and depth-survey.csv next to this script; --shapes adds a second pass that fits
depth and T14 together per sector (sector_shapes) and writes depth-survey-shapes.csv. depth_survey_summary.py
prints the floor and calendar.
"""
import json, os, sys
import numpy as np, pandas as pd
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
EV = pd.read_csv(os.path.join(HERE, 'etv-events.csv'))
SM = pd.read_csv(os.path.join(HERE, 'etv-summary.csv'))
NSUB = 15


def trap(dt, D, T14, f12):
    """unit trapezoid of depth D, full duration T14, ingress fraction f12 of T14 (0 < f12 <= 0.5)"""
    a = np.abs(dt); t12 = f12 * T14; flat = T14 / 2 - t12
    y = np.where(a <= flat, 1.0, np.where(a < T14 / 2, (T14 / 2 - a) / max(t12, 1e-9), 0.0))
    return D * y


def smeared(dt, cad, D, T14, f12):
    off = (np.arange(NSUB) + 0.5) / NSUB - 0.5
    return trap(dt[:, None] + cad[:, None] * off[None, :], D, T14, f12).mean(axis=1)


def target(tic, src, P):
    d = pd.read_csv(src).dropna(subset=['btjd', 'normalized_raw_sap'])
    m = json.load(open(os.path.join(os.path.dirname(src), 'measurements.json')))
    durs = [e.get('duration_days') for e in m.get('events', []) if e.get('duration_days')]
    w = float(np.median(durs)) if durs else (m.get('search_duration_days') or 0.1)
    ev = EV[EV.tic == tic]
    pts = []
    for _, e in ev.iterrows():
        g = d[(d.sector == e.sector) & (np.abs(d.btjd - e.t_mid) < 3 * w)]
        if len(g) < 10: continue
        dt = g.btjd.values - e.t_mid; f = g.normalized_raw_sap.values
        cad = np.median(np.diff(np.sort(g.btjd.values)))
        oot = np.abs(dt) > 0.65 * w
        if oot.sum() < 5 or (dt[oot] < 0).sum() < 2 or (dt[oot] > 0).sum() < 2: continue
        c = np.polyfit(dt[oot], f[oot], 1); f = f / np.polyval(c, dt)
        pts.append(pd.DataFrame(dict(dt=dt, f=f, cad=cad, sector=e.sector, cycle=e.cycle, t=e.t_mid)))
    if len(pts) < 4: return None
    A = pd.concat(pts)
    dt, f, cad = A.dt.values, A.f.values, A.cad.values
    D0 = max(1 - np.percentile(f[np.abs(dt) < 0.2 * w], 10), 1e-4)
    res = lambda p: (1 - smeared(dt, cad, p[0], p[1], p[2])) - f
    try:
        s = least_squares(res, [D0, w, 0.3], bounds=([0, 0.2 * w, 0.02], [1, 3 * w, 0.5]))
    except Exception:
        return None
    D, T14, f12 = s.x
    rows = []
    for (sec, cyc), g in A.groupby(['sector', 'cycle']):
        x = g.dt.values; y = g.f.values - 1
        S = -smeared(x, g.cad.values, 1.0, T14, f12)
        if np.sum(S < -0.5) < 2: continue                         # need points inside the flat part or near it
        M = np.vstack([np.ones_like(x), x, S]).T
        c, *_ = np.linalg.lstsq(M, y, rcond=None)
        r = y - M @ c; s2 = np.sum(r * r) / max(len(x) - 3, 1)
        C = s2 * np.linalg.inv(M.T @ M)
        rows.append(dict(tic=tic, sector=int(sec), cycle=int(cyc), t=g.t.iloc[0], cadence_min=round(g.cad.iloc[0] * 1440, 2),
                         depth=c[2], err=np.sqrt(C[2, 2])))
    if len(rows) < 4: return None
    e = pd.DataFrame(rows)
    e = e[(e.depth > 0.3 * D) & (e.depth < 2.0 * D)]
    sec = []
    for s_, g in e.groupby('sector'):
        W = 1 / g.err**2; mu = np.sum(W * g.depth) / W.sum(); se = 1 / np.sqrt(W.sum())
        if len(g) >= 2:
            sc = np.sqrt(np.sum(W * (g.depth - mu)**2) / (len(g) - 1) / W.sum())
            se = max(se, sc)
        sec.append(dict(tic=tic, sector=s_, t=g.t.mean(), n=len(g), cadence_min=g.cadence_min.iloc[0], depth=mu, err=se))
    S_ = pd.DataFrame(sec)
    return e, S_, dict(D=D, T14_d=T14, f12=f12, w=w)


def stats(S_):
    W = 1 / S_.err**2; mu = np.sum(W * S_.depth) / W.sum()
    chi = float(np.sum(W * (S_.depth - mu)**2))
    yr = (S_.t - S_.t.mean()) / 365.25
    if len(S_) >= 3 and yr.std() > 0.3:
        M = np.vstack([np.ones(len(S_)), yr]).T
        C = np.linalg.inv(M.T @ (M * W.values[:, None])); c = C @ (M.T @ (W * S_.depth))
        slope, se = c[1] / mu * 100, np.sqrt(C[1, 1]) / mu * 100
        chil = float(np.sum(W * (S_.depth - M @ c)**2))
    else:
        slope = se = chil = np.nan
    return mu, chi, slope, se, chil, float(np.max(np.abs(S_.depth / mu - 1)))


if __name__ == '__main__' and '--shapes' not in sys.argv:
    out_e, out_s, rows = [], [], []
    for _, r in SM.iterrows():
        tic = r.tic
        try:
            got = target(tic, r.source, r.P_d)
        except Exception as ex:
            print(tic, 'failed', ex, file=sys.stderr); continue
        if got is None: continue
        e, S_, shp = got
        out_e.append(e); out_s.append(S_)
        if len(S_) < 2: continue
        mu, chi, slope, se, chil, dev = stats(S_)
        rows.append(dict(tic=tic, P_d=r.P_d, n_sectors=len(S_), n_events=len(e), span_yr=round((S_.t.max() - S_.t.min()) / 365.25, 2),
                         depth_ppt=round(mu * 1e3, 2), T14_h=round(shp['T14_d'] * 24, 2), ingress_frac=round(shp['f12'], 3),
                         chi2=round(chi, 1), dof=len(S_) - 1, max_frac_dev=round(dev, 4),
                         trend_pct_per_yr=round(slope, 3) if slope == slope else np.nan,
                         trend_err=round(se, 3) if se == se else np.nan, chi2_after_trend=round(chil, 1) if chil == chil else np.nan,
                         median_sector_err_pct=round(float(np.median(S_.err / mu)) * 100, 3)))
        print(tic, len(S_), round(chi, 1), rows[-1]['trend_pct_per_yr'], file=sys.stderr)
    pd.concat(out_s).round(7).to_csv(os.path.join(HERE, 'depth-survey-sectors.csv'), index=False)
    pd.DataFrame(rows).to_csv(os.path.join(HERE, 'depth-survey.csv'), index=False)
    print(len(rows), 'targets with two or more sectors')


def sector_shapes(tic, src, P):
    """Per-sector fit of depth and T14 together (ingress fraction fixed at the all-sector value), on the
    stacked, cadence-smeared events of each sector. A dilution error scales depth only; a change of
    inclination changes the duration as well."""
    d = pd.read_csv(src).dropna(subset=['btjd', 'normalized_raw_sap'])
    m = json.load(open(os.path.join(os.path.dirname(src), 'measurements.json')))
    durs = [e.get('duration_days') for e in m.get('events', []) if e.get('duration_days')]
    w = float(np.median(durs)) if durs else (m.get('search_duration_days') or 0.1)
    got = target(tic, src, P)
    if got is None: return None
    _, _, shp = got
    ev = EV[EV.tic == tic]; out = []
    for sec, es in ev.groupby('sector'):
        pts = []
        for _, e in es.iterrows():
            g = d[(d.sector == sec) & (np.abs(d.btjd - e.t_mid) < 3 * w)]
            if len(g) < 10: continue
            dt = g.btjd.values - e.t_mid; f = g.normalized_raw_sap.values
            cad = np.median(np.diff(np.sort(g.btjd.values)))
            oot = np.abs(dt) > 0.65 * w
            if oot.sum() < 5 or (dt[oot] < 0).sum() < 2 or (dt[oot] > 0).sum() < 2: continue
            c = np.polyfit(dt[oot], f[oot], 1); f = f / np.polyval(c, dt)
            pts.append((dt, f, np.full(len(dt), cad), len(pts)))
        if not pts: continue
        dt = np.concatenate([p[0] for p in pts]); f = np.concatenate([p[1] for p in pts]); cad = np.concatenate([p[2] for p in pts])
        res = lambda p: (1 - smeared(dt, cad, p[0], p[1], shp['f12'])) - f
        s = least_squares(res, [shp['D'], shp['T14_d']], bounds=([0, 0.3 * shp['T14_d']], [1, 2 * shp['T14_d']]))
        J = s.jac; r = s.fun; s2 = np.sum(r * r) / max(len(r) - 2, 1)
        try:
            C = s2 * np.linalg.inv(J.T @ J)
        except np.linalg.LinAlgError:
            continue
        # per-event scatter of the stacked fit, to calibrate red noise: refit each event's T14 with depth free
        tt = []
        for p in pts:
            if len(pts) < 2: break
            rr = lambda q: (1 - smeared(p[0], p[2], q[0], q[1], shp['f12'])) - p[1]
            try:
                q = least_squares(rr, s.x, bounds=([0, 0.3 * shp['T14_d']], [1, 2 * shp['T14_d']]))
                tt.append(q.x[1])
            except Exception:
                pass
        eT = np.sqrt(C[1, 1])
        if len(tt) >= 2: eT = max(eT, np.std(tt, ddof=1) / np.sqrt(len(tt)))
        out.append(dict(tic=tic, sector=int(sec), n=len(pts), cadence_min=round(cad[0] * 1440, 2), depth=s.x[0], depth_err=np.sqrt(C[0, 0]),
                        T14_h=s.x[1] * 24, T14_err_h=eT * 24, T14_formal_h=np.sqrt(C[1, 1]) * 24))
    return pd.DataFrame(out), shp


if __name__ == '__main__' and '--shapes' in sys.argv:
    # second pass: python3 reviews/duet-findings/timing/depth_survey.py --shapes  (writes depth-survey-shapes.csv)
    import warnings; warnings.filterwarnings('ignore')
    out = []
    for _, r in SM.iterrows():
        try:
            g = sector_shapes(r.tic, r.source, r.P_d)
        except Exception:
            continue
        if g is None: continue
        o, shp = g; o['f12'] = shp['f12']; o['P_d'] = r.P_d; out.append(o)
    pd.concat(out).round(6).to_csv(os.path.join(HERE, 'depth-survey-shapes.csv'), index=False)
