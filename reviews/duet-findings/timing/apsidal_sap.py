"""The apsidal survey (apsidal_survey.py) re-timed on QLP's raw SAP flux.

ruwe_all_sectors.load takes QLP's detrended flux (KSPSAP_FLUX or DET_FLUX) unless raw=True, and that detrending
removes most of an eclipse that lasts more than a few hours (host-table/sparse_period_fix.py, r1785_period.py). Many
eccentric A systems have eclipses of 6-20 h, and most of their sectors exist only as QLP light curves. Here every
system in the apsidal forecast that apsidal_measure.py does not time (all but A8, A55 and A119) is timed again with
the same machinery, QLP sectors read as SAP flux (TESS-SPOC and SPOC stay PDCSAP), and for each QLP sector the
primary depth in the two fluxes is compared (the eclipse's surviving fraction in the detrended flux).
The drift is then measured both ways: from sectors holding both eclipses (apsidal_survey.py's rule) and from
seasons: sectors less than 60 d apart form a season, and each season gives (weighted mean secondary O-C) minus
(weighted mean primary O-C) over all its eclipses (each mean's error scaled by its sector-to-sector scatter), so
that a long-period system whose sectors rarely hold both eclipses still counts; across sectors the difference no
longer cancels a light-travel or clock shift that changes within a season, and a season whose primary and secondary
mid-times lie more than 0.25 yr apart is dropped.

Needs numpy, pandas, astropy. Run from the repository root (network: stpubdata); takes review ids as arguments
(default: all); writes timing/apsidal-sap-events.csv, timing/apsidal-sap-depths.csv and timing/apsidal-sap.csv
and prints to timing/apsidal-sap-output.txt. `--summary` rebuilds the output from the CSVs."""
import os, sys, shutil
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruwe_all_sectors as R
from apsidal_survey import drift, signed

F = 'reviews/duet-findings/timing/apsidal-forecast.csv'
DONE = 'reviews/duet-findings/timing/apsidal-measure.csv'
SURV = 'reviews/duet-findings/timing/apsidal-survey.csv'
ACC = 'accepted-systems.csv'
EV = os.environ.get('SAP_EV', 'reviews/duet-findings/timing/apsidal-sap-events.csv')
DEP = os.environ.get('SAP_DEP', 'reviews/duet-findings/timing/apsidal-sap-depths.csv')
OUTC = 'reviews/duet-findings/timing/apsidal-sap.csv'
OUTT = 'reviews/duet-findings/timing/apsidal-sap-output.txt'
_load = R.load
GAP = 60.0


def seasons(sm):
    s = sm.groupby('sector').btjd.mean().sort_values()
    lab, k, prev = {}, 0, None
    for sec, t in s.items():
        if prev is not None and t - prev > GAP:
            k += 1
        lab[sec] = k; prev = t
    return lab


def season_table(ev):
    sm = R.sector_means(ev)
    lab = seasons(sm); sm['season'] = sm.sector.map(lab)
    rows = []
    for k, g in sm.groupby('season'):
        p, s = g[g.kind == 'pri'], g[g.kind == 'sec']
        if p.empty or s.empty:
            continue
        def wm(x):
            W = 1 / x.err_min ** 2
            return np.sum(W * x.oc_min) / W.sum(), 1 / np.sqrt(W.sum()), np.sum(W * x.btjd) / W.sum()
        mp, ep, tp = wm(p); ms, es, ts = wm(s)
        # inflate each mean by the sector-to-sector scatter when that exceeds the errors
        sp = np.sqrt(max(1, np.sum((p.oc_min - mp) ** 2 / p.err_min ** 2) / max(len(p) - 1, 1))) if len(p) > 1 else 1
        ss = np.sqrt(max(1, np.sum((s.oc_min - ms) ** 2 / s.err_min ** 2) / max(len(s) - 1, 1))) if len(s) > 1 else 1
        rows.append(dict(season=k, sectors=' '.join(str(x) for x in sorted(g.sector.unique())),
                         n_pri=int(p.n.sum()), n_sec=int(s.n.sum()), t_pri=tp, t_sec=ts, t=(tp + ts) / 2,
                         d_min=ms - mp, err_min=np.hypot(ep * sp, es * ss), sep_yr=abs(ts - tp) / 365.25))
    return pd.DataFrame(rows)


def analyse(rid, ev, f):
    fc = f.loc[rid]
    row = dict(review_id=rid, P_d=float(fc.P_d), gaia_e=fc.gaia_e, gaia_omega=fc.gaia_omega, evolved=bool(fc.evolved),
               sec_phase=float(ev.sec_phase.iloc[0]), sec_snr=float(ev.sec_snr.iloc[0]))
    if (ev.kind == 'sec').sum() == 0:
        return dict(row, note='secondary below S/N 30'), None
    st = season_table(ev)
    if st.empty:
        return dict(row, n_seasons=0, note='0 seasons with both eclipses'), st
    st = st[st.sep_yr <= 0.25]
    row['seasons'] = ' '.join(f"{r.sectors.replace(' ', '+')}:{r.d_min:+.2f}+-{r.err_min:.2f}" for _, r in st.iterrows())
    if len(st) < 2 or np.ptp(st.t) / 365.25 < 0.5:
        return dict(row, n_seasons=len(st), note=f'{len(st)} seasons with both eclipses'), st
    t, d, e = st.t.values, st.d_min.values, st.err_min.values
    if len(st) == 2:
        s, se_, jit = (d[1] - d[0]) / (np.ptp(t) / 365.25), np.hypot(*e) / (np.ptp(t) / 365.25), np.nan
    else:
        s, se_, jit = drift(t, d, e)
    row.update(n_seasons=len(st), span_yr=round(np.ptp(t) / 365.25, 2), drift_min_per_yr=round(s, 4),
               drift_err=round(se_, 4), scatter_min=round(jit, 3) if np.isfinite(jit) else np.nan)
    a, b = signed(row, fc)
    row.update(forecast_signed=round(a, 3) if np.isfinite(a) else np.nan, gr_signed=round(b, 3) if np.isfinite(b) else np.nan)
    return row, st




def load_raw(k, raw=False):
    return _load(k, raw=True)


def depths(rid, tic, eph):
    """primary depth (median in the central half of the eclipse, flattened) in QLP's detrended and SAP flux"""
    P, t0, D = eph['P'], eph['t0'], eph['D']; w = 2.2 * D; rows = []
    for k in R.keys(tic):
        if R.product(k) != 'qlp' or R.sector(k) in (14, 15) or R.sector(k) >= 100:
            continue
        d = {}
        for raw in (False, True):
            r = _load(k, raw=raw)
            if r is None:
                break
            t, f = r; y = R.flatten(t, f, P, t0, w)
            inn = np.abs(((t - t0) / P + 0.5) % 1 - 0.5) * P < D / 4
            if inn.sum() < 3:
                break
            d[raw] = -np.median(y[inn])
        if len(d) == 2:
            rows.append(dict(review_id=rid, sector=R.sector(k), depth_det=d[False], depth_sap=d[True]))
    return rows


def one(rid, f, acc):
    fc = f.loc[rid]; P0 = float(fc.P_d); tic = int(acc.loc[rid, 'tic'])
    R.CACHE = os.path.join(os.path.expanduser('~/.cache/eba-tess'), 'sap-' + rid)
    try:
        R.load = load_raw
        ev, eph = R.run(rid, tic, P0, sec_min=30, durs=(0.04, 0.06, 0.1, 0.15, 0.22, 0.3, 0.45, 0.65))
        R.load = _load
        dep = depths(rid, tic, eph) if ev is not None else []
    finally:
        R.load = _load
        shutil.rmtree(R.CACHE, ignore_errors=True)
    if ev is not None:
        ev['sec_phase'] = eph['sec_phase']; ev['sec_snr'] = eph['sec_snr']; ev['P_fit'] = eph['P']; ev['box_d'] = eph['D']
    return ev, dep


def sector_drift(ev):
    sm = R.sector_means(ev)
    pr = sm[sm.kind == 'pri'].set_index('sector'); se = sm[sm.kind == 'sec'].set_index('sector')
    both = pr.index.intersection(se.index)
    if len(both) < 2:
        return dict(n_both=len(both))
    t = pr.loc[both, 'btjd'].values; d = (se.loc[both, 'oc_min'] - pr.loc[both, 'oc_min']).values
    e = np.hypot(se.loc[both, 'err_min'].values, pr.loc[both, 'err_min'].values); span = np.ptp(t) / 365.25
    if span < 0.5:
        return dict(n_both=len(both))
    if len(both) == 2:
        s, se_ = (d[1] - d[0]) / span, np.hypot(*e) / span
    else:
        s, se_, _ = drift(t, d, e)
    return dict(n_both=len(both), span_both=round(span, 2), drift_sector=round(s, 4), err_sector=round(se_, 4),
                shifts=' '.join(f's{x}:{y:+.2f}+-{z:.2f}' for x, y, z in zip(both, d, e)))


def summary(f):
    ev = pd.read_csv(EV); dep = pd.read_csv(DEP) if os.path.exists(DEP) else pd.DataFrame(columns=['review_id'])
    sv = pd.read_csv(SURV).set_index('review_id')
    rows = []
    for rid, g in ev.groupby('review_id', sort=False):
        g = g.copy(); fc = f.loc[rid]
        row = dict(review_id=rid, P_d=float(fc.P_d), gaia_e=fc.gaia_e, gaia_omega=fc.gaia_omega, evolved=bool(fc.evolved),
                   sec_phase=float(g.sec_phase.iloc[0]), sec_snr=float(g.sec_snr.iloc[0]), box_h=float(g.box_d.iloc[0]) * 24)
        dd = dep[dep.review_id == rid]
        if len(dd):
            fr = (dd.depth_det / dd.depth_sap).clip(-1, 2)
            row.update(qlp_sectors=len(dd), surviving_median=round(float(fr.median()), 3), surviving_min=round(float(fr.min()), 3))
        if (g.kind == 'sec').any():
            row.update(sector_drift(g))
            r2, st = analyse(rid, g, f)
            for c in ('n_seasons', 'span_yr', 'drift_min_per_yr', 'drift_err', 'seasons'):
                row[c] = r2.get(c, np.nan)
        else:
            row['note'] = 'secondary below S/N 30'
        a, b = signed(dict(sec_phase=row['sec_phase']), fc)
        row.update(forecast_signed=a, gr_signed=b)
        if rid in sv.index:
            o = sv.loc[rid]
            row.update(old_sec_phase=o.sec_phase, old_sec_snr=o.sec_snr, old_drift=o.drift_min_per_yr, old_err=o.drift_err, old_note=o.note)
        rows.append(row)
    s = pd.DataFrame(rows)
    for c in ('drift_sector', 'err_sector', 'drift_min_per_yr', 'drift_err', 'surviving_median', 'n_seasons', 'note', 'old_drift'):
        if c not in s:
            s[c] = np.nan
    s.to_csv(OUTC, index=False)
    L = [f"{len(s)} A systems re-timed with QLP's SAP flux (TESS-SPOC/SPOC PDCSAP unchanged; secondaries at stacked S/N >= 30)"]
    q = s[s.surviving_median.notna()]
    L.append(f"QLP primary depth surviving in the detrended flux (median per system over its QLP sectors): "
             f"{(q.surviving_median < 0.5).sum()} of {len(q)} systems keep less than half, {(q.surviving_median < 0.8).sum()} less than 0.8; "
             f"box durations of those under half: {q[q.surviving_median < 0.5].box_h.min():.1f}-{q[q.surviving_median < 0.5].box_h.max():.1f} h, "
             f"of the rest {q[q.surviving_median >= 0.5].box_h.min():.1f}-{q[q.surviving_median >= 0.5].box_h.max():.1f} h")
    L.append('Under half: ' + ', '.join(f"{r.review_id} ({r.surviving_median:.2f}, {r.box_h:.1f} h)" for _, r in q[q.surviving_median < 0.5].sort_values('surviving_median').iterrows()))
    L.append('')
    L.append('id     P(d)   box(h) surv  phase2  S/N   | SAP: sectors-both drift          seasons drift            | detrended survey drift   | forecast')
    has = s[s.drift_sector.notna() | s.drift_min_per_yr.notna() | s.old_drift.notna()].copy()
    has['k'] = has[['err_sector', 'drift_err']].min(axis=1)
    for _, r in has.sort_values('k').iterrows():
        f1 = f"{int(r.n_both) if np.isfinite(r.get('n_both', np.nan)) else 0:2d} {r.drift_sector:+8.3f} ± {r.err_sector:6.3f}" if np.isfinite(r.drift_sector) else ' ' * 23
        f2 = f"{int(r.n_seasons):2d} {r.drift_min_per_yr:+8.3f} ± {r.drift_err:6.3f}" if np.isfinite(r.drift_min_per_yr) else ' ' * 23
        f3 = f"{r.old_drift:+8.3f} ± {r.old_err:6.3f}" if np.isfinite(r.old_drift) else ' ' * 19
        sv_ = f"{r.surviving_median:4.2f}" if np.isfinite(r.surviving_median) else '  - '
        L.append(f"{r.review_id:5s} {r.P_d:7.3f} {r.box_h:5.1f} {sv_} {r.sec_phase:6.4f} {r.sec_snr:6.0f} | {f1}   {f2} | {f3} | {r.forecast_signed:+7.3f}"
                 + ('  evolved' if r.evolved else ''))
    L.append('')
    ch = s[(np.abs(s.sec_phase - s.old_sec_phase) > 0.01) & s.old_sec_phase.notna()]
    L.append('Secondary phase moved by more than 0.01 against the detrended run: ' +
             (', '.join(f"{r.review_id} ({r.old_sec_phase:.4f} S/N {r.old_sec_snr:.0f} -> {r.sec_phase:.4f} S/N {r.sec_snr:.0f})" for _, r in ch.iterrows()) or 'none'))
    gained = s[(s.old_sec_snr < 30) & (s.sec_snr >= 30)]
    L.append('Secondary reaches S/N 30 only in SAP flux: ' + (', '.join(f"{r.review_id} ({r.old_sec_snr:.0f} -> {r.sec_snr:.0f})" for _, r in gained.iterrows()) or 'none'))
    L.append('')
    L.append('Season differences in SAP flux (sectors: secondary O-C minus primary O-C, min):')
    for _, r in s.iterrows():
        if isinstance(r.get('seasons'), str) and r.seasons:
            L.append(f"  {r.review_id}: {r.seasons}")
    open(OUTT, 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))


def main():
    f = pd.read_csv(F).set_index('review_id')
    if '--summary' in sys.argv:
        return summary(f)
    acc = pd.read_csv(ACC).set_index('review_id')
    done = set(pd.read_csv(DONE).review_id)
    ids = [a for a in sys.argv[1:] if not a.startswith('--')] or [r for r in f.index if r not in done and r not in ('A55', 'A8', 'A119')]
    old = pd.read_csv(EV) if os.path.exists(EV) else pd.DataFrame()
    od = pd.read_csv(DEP) if os.path.exists(DEP) else pd.DataFrame()
    for rid in ids:
        if not old.empty and rid in set(old.review_id):
            continue
        try:
            ev, dep = one(rid, f, acc)
        except Exception as x:
            print(rid, 'error', type(x).__name__, x, flush=True); continue
        if ev is None:
            print(rid, 'no light curves', flush=True); continue
        old = pd.concat([old, ev], ignore_index=True); old.to_csv(EV, index=False)
        od = pd.concat([od, pd.DataFrame(dep)], ignore_index=True); od.to_csv(DEP, index=False)
        print(rid, len(ev), 'events', flush=True)
    summary(f)


if __name__ == '__main__':
    main()
