"""Primary-to-secondary eclipse interval drift for every A system in the apsidal forecast (apsidal-forecast.csv)
that apsidal_measure.py does not already time, with the forecast given a sign.

Timing: the machinery of ruwe_all_sectors.py (TESS-SPOC/SPOC/QLP light curves from MAST's public bucket, secondaries
fitted when the stacked secondary has S/N >= 30), sector means, and a weighted line through
(secondary O-C) - (primary O-C) against time, with a scatter term added until reduced chi-square is 1, as in
apsidal_measure.py. Clock faults cancel in the difference.

Sign: to first order the interval T2 - T1 = P/2 + (2P/pi) e cos(w), so d(T2 - T1)/dt = -(2P/pi) e sin(w) dw/dt.
Gaia's omega is fixed to the eclipse convention by matching the sign of Gaia's e cos(w) to the measured secondary
phase (phase - 0.5 = (2/pi) e cos w); where |phase - 0.5| < 0.005 or Gaia's |cos w| < 0.2 the sign is left open.
dw/dt is GR plus tides from the forecast table (gr_deg_per_yr x (1 + tide_over_gr)).

QLP sectors are read as detrended flux here; apsidal_sap.py repeats the survey on QLP SAP flux, which keeps long eclipses.
Needs numpy, pandas, astropy. Run from the repository root (network: stpubdata); takes review ids as arguments
(default: all not in apsidal-measure.csv, except A55, A8 and A119); prints to timing/apsidal-survey-output.txt and
writes timing/apsidal-survey.csv. A second pass with --summary rebuilds the output from the CSV."""
import os, sys, json, shutil
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruwe_all_sectors as R

F = 'reviews/duet-findings/timing/apsidal-forecast.csv'
DONE = 'reviews/duet-findings/timing/apsidal-measure.csv'
ACC = 'accepted-systems.csv'
OUTC = 'reviews/duet-findings/timing/apsidal-survey.csv'
OUTT = 'reviews/duet-findings/timing/apsidal-survey-output.txt'
PART = os.path.expanduser('~/.cache/eba-tess/apsidal-survey')


def drift(t, d, e):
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
    return c[1], ce[1], jit


def one(rid, f, acc):
    fc = f.loc[rid]; P0 = float(fc.P_d); tic = int(acc.loc[rid, 'tic'])
    R.CACHE = os.path.join(os.path.expanduser('~/.cache/eba-tess'), 'sv-' + rid)
    try:
        ev, eph = R.run(rid, tic, P0, sec_min=30, durs=(0.04, 0.06, 0.1, 0.15, 0.22, 0.3))
    finally:
        shutil.rmtree(R.CACHE, ignore_errors=True)
    row = dict(review_id=rid, tic=tic, P_d=P0, gaia_e=fc.gaia_e, gaia_omega=fc.gaia_omega, evolved=bool(fc.evolved))
    if ev is None:
        return dict(row, note='no light curves')
    sm = R.sector_means(ev)
    pr = sm[sm.kind == 'pri'].set_index('sector'); se = sm[sm.kind == 'sec'].set_index('sector')
    both = pr.index.intersection(se.index)
    row.update(P_fit=round(eph['P'], 8), sec_phase=round(eph['sec_phase'], 4), sec_snr=round(eph['sec_snr'], 1),
               sectors=' '.join(str(s) for s in sorted(pr.index)), both=' '.join(str(s) for s in both))
    if len(both) < 2:
        return dict(row, note=f'{len(both)} sectors with both eclipses')
    t = pr.loc[both, 'btjd'].values; d = (se.loc[both, 'oc_min'] - pr.loc[both, 'oc_min']).values
    e = np.hypot(se.loc[both, 'err_min'].values, pr.loc[both, 'err_min'].values)
    span = np.ptp(t) / 365.25
    if span < 0.5:
        return dict(row, note=f'{len(both)} sectors with both eclipses within {span:.2f} yr')
    if len(both) == 2:
        s, se_ = (d[1] - d[0]) / (np.ptp(t) / 365.25), np.hypot(e[0], e[1]) / (np.ptp(t) / 365.25); jit = np.nan
    else:
        s, se_, jit = drift(t, d, e)
    row.update(n_both=len(both), span_yr=round(span, 2), drift_min_per_yr=round(s, 4), drift_err=round(se_, 4),
               scatter_min=round(jit, 3) if np.isfinite(jit) else '',
               shifts=' '.join(f's{x}:{y:+.2f}+-{z:.2f}' for x, y, z in zip(both, d, e)))
    return row


def signed(row, fc):
    """signed forecast in min/yr, or nan when the convention can't be fixed"""
    e, w = fc.gaia_e, np.radians(fc.gaia_omega); dph = row['sec_phase'] - 0.5
    if not np.isfinite(w) or abs(dph) < 0.005 or abs(np.cos(w)) < 0.2:
        return np.nan, np.nan
    if np.sign(np.cos(w)) != np.sign(dph):
        w = w + np.pi
    rate = np.radians(fc.gr_deg_per_yr * (1 + fc.tide_over_gr))
    gr = np.radians(fc.gr_deg_per_yr)
    k = -(2 * fc.P_d / np.pi) * e * np.sin(w) * 1440
    return k * rate, k * gr


def summary():
    f = pd.read_csv(F).set_index('review_id'); s = pd.read_csv(OUTC)
    d0 = pd.read_csv(DONE).rename(columns={'n_sectors': 'n_both'})          # apsidal_measure.py's systems
    d0['P_d'] = [f.loc[r, 'P_d'] for r in d0.review_id]
    for c in ('gaia_e', 'gaia_omega', 'evolved'):
        d0[c] = [f.loc[r, c] for r in d0.review_id]
    s = pd.concat([s, d0[[c for c in d0.columns if c in s.columns or c == 'n_both']]], ignore_index=True)
    L = [f"{len(s)} A systems from the apsidal forecast, timed in every TESS sector on MAST's public bucket (secondaries fitted at stacked S/N >= 30)"]
    m = s[s.drift_min_per_yr.notna()].copy()
    L.append(f"{len(m)} have both eclipses in sectors at least half a year apart; the rest: " +
             '; '.join(f"{n} {k}" for k, n in s[s.drift_min_per_yr.isna()].note.str.replace(r'^\d+ ', 'n ', regex=True).value_counts().items()))
    fs, gs = [], []
    for _, r in m.iterrows():
        a, b = signed(r, f.loc[r.review_id]); fs.append(a); gs.append(b)
    m['forecast_signed'] = np.round(fs, 3); m['gr_signed'] = np.round(gs, 3)
    m['z_forecast'] = np.round((m.drift_min_per_yr - m.forecast_signed) / m.drift_err, 2)
    m['z_zero'] = np.round(m.drift_min_per_yr / m.drift_err, 2)
    m['forecast_mag'] = [f.loc[r, 'interval_change_2019_2028_min'] / 9 for r in m.review_id]
    m['range'] = [f.loc[r, 'range_k2_min'] for r in m.review_id]
    L.append('')
    L.append('id     P(d)    e     w   phase2  sectors-both span(yr)  drift(min/yr)       forecast  GR-only   (drift-fc)/err')
    for _, r in m.sort_values('drift_err').iterrows():
        L.append(f"{r.review_id:5s} {r.P_d:7.3f} {r.gaia_e:5.2f} {r.gaia_omega:5.1f} {r.sec_phase:6.4f} {int(r.n_both):3d} {r.span_yr:9.2f}   "
                 f"{r.drift_min_per_yr:+8.3f} ± {r.drift_err:6.3f}   {r.forecast_signed:+7.3f}  {r.gr_signed:+7.3f}   {r.z_forecast:+6.1f}"
                 + ('  evolved' if r.evolved else ''))
    good = m[np.isfinite(m.forecast_signed) & (m.drift_err < 0.5)]
    L.append('')
    L.append(f"With a signed forecast and drift error < 0.5 min/yr: {len(good)} systems; chi2 against the forecast "
             f"{np.sum(good.z_forecast ** 2):.1f} for {len(good)}, against no drift {np.sum(good.z_zero ** 2):.1f}")
    out = good[np.abs(good.z_forecast) > 3]
    L.append('More than 3 sigma from the forecast: ' + (', '.join(f"{r.review_id} ({r.drift_min_per_yr:+.3f} ± {r.drift_err:.3f} against "
             f"{r.forecast_signed:+.3f})" for _, r in out.iterrows()) or 'none'))
    m.to_csv(OUTC.replace('.csv', '-signed.csv'), index=False)
    txt = '\n'.join(L); print(txt); open(OUTT, 'w').write(txt + '\n')


def main():
    if '--summary' in sys.argv:
        return summary()
    f = pd.read_csv(F).set_index('review_id'); acc = pd.read_csv(ACC).set_index('review_id')
    done = set(pd.read_csv(DONE).review_id) | {'A154', 'A44', 'A61', 'A147', 'A78', 'A121', 'A29', 'A47', 'A55', 'A8', 'A119'}
    ids = [a for a in sys.argv[1:] if not a.startswith('-')] or [r for r in f.index if r not in done]
    os.makedirs(PART, exist_ok=True)
    for rid in ids:
        p = os.path.join(PART, rid + '.json')
        if os.path.exists(p):
            continue
        try:
            row = one(rid, f, acc)
        except Exception as ex:
            row = dict(review_id=rid, note=f'error {type(ex).__name__}')
        json.dump(row, open(p, 'w'), default=float); print(rid, row.get('note', ''), row.get('drift_min_per_yr', ''), flush=True)
    rows = [json.load(open(os.path.join(PART, x))) for x in sorted(os.listdir(PART)) if x.endswith('.json')]
    pd.DataFrame(rows).to_csv(OUTC, index=False)


if __name__ == '__main__':
    main()
