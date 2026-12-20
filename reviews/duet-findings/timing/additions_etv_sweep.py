"""Eclipse-timing sweep of the December 19 additions (R2021-R2920) on the fold review's per-eclipse primary times.
Times: reviews/2026-12-19-dr4-fold-review/stars/<TIC>/phot.json 'events' (used == 1): QLP to sector 98 and later QLP
sectors corrected for QLP's clock faults with time_offsets.correction_min (s14, 15, 80, 83 and 85 from each star's own
cube clock measurement, qlp-cube-clock.csv, s14-15 left out where neither that nor a TESS-SPOC re-time exists;
s100-101 frozen correction; s102+ no barycentric correction); full-frame cube times (source
'ffi') are barycentric and left as they are. Each sector's weighted mean O-C against a line fitted to all events, its
error the larger of the formal error and the within-sector scatter over sqrt(n), with a 0.3 min floor.
Kept: >= 4 sectors over >= 1 yr. Tests on sector means: chi2 of a line and of a parabola; 'lone' marks a system whose
excess vanishes when its single worst sector is dropped. Secondaries: where additions-separation-sectors.json has the
star (QLP to s98, template shifts of both eclipses in the same sector), the sector means of primary and secondary
shifts are compared: a third star moves both together (correlation near +1, small differential range).
Writes additions-etv-sweep.csv and additions-etv-sectors.csv; prints what is kept in additions-etv-sweep-output.txt.
Run from the repository root: python3 reviews/duet-findings/timing/additions_etv_sweep.py (numpy, pandas, scipy)."""
import os, sys, json, csv, math
import numpy as np, pandas as pd
from scipy.stats import chi2 as C2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from time_offsets import correction_min, extra_err_min, S1415_SHIFT_MIN, _cube  # noqa: E402
ROOT = os.path.join(HERE, '..', '..', '..')
FR = os.path.join(ROOT, 'reviews', '2026-12-19-dr4-fold-review', 'stars')
host = pd.read_csv(os.path.join(ROOT, 'reviews', '2026-12-19-dr4-adjudication', 'host-stars.csv'), encoding='utf-8-sig', dtype={'tic': str})
sepj = json.load(open(os.path.join(HERE, 'additions-separation-sectors.json')))
FLOOR = 0.3

rows, secrows = [], []
for _, h in host.iterrows():
    f = os.path.join(FR, h.tic, 'phot.json')
    if not os.path.exists(f): continue
    d = json.load(open(f)); cols = d['events_columns']
    ev = pd.DataFrame(d['events'], columns=cols); ev = ev[ev.used == 1]
    # s14-15 QLP times with neither a TESS-SPOC re-time nor a cube clock measurement: left out
    ev = ev[~((ev.source == 'qlp') & ev.sector.isin([14, 15]) & ~np.array([(h.tic, int(x)) in S1415_SHIFT_MIN or (h.tic, int(x)) in _cube() for x in ev.sector]))]
    if len(ev) < 6: continue
    t = ev.time_btjd.values.astype(float); sec = ev.sector.values.astype(int)
    qlp = (ev.source == 'qlp').values
    corr = np.where(qlp, correction_min(sec, t, h.ra_deg, h.dec_deg, tic=h.tic), 0.0)
    err = np.hypot(ev.time_err_d.values * 1440, np.where(qlp, extra_err_min(sec, tic=h.tic, btjd=t), 0.0))
    tc = t - corr / 1440
    n = ev.cycle.values.astype(float)
    w = err ** -2; X = np.vstack([np.ones_like(n), n]).T
    c = np.linalg.lstsq(X * np.sqrt(w)[:, None], tc * np.sqrt(w), rcond=None)[0]
    oc = (tc - X @ c) * 1440
    S = []
    for s in np.unique(sec):
        m = sec == s; ww = w[m]; mu = np.sum(ww * oc[m]) / ww.sum(); e = ww.sum() ** -0.5
        if m.sum() > 1: e = max(e, oc[m].std(ddof=1) / math.sqrt(m.sum()))
        S.append((s, t[m].mean(), mu, max(e, FLOOR), m.sum(), 'ffi' if not qlp[m].any() else 'qlp'))
    S = pd.DataFrame(S, columns=['sector', 'btjd', 'oc_min', 'err_min', 'n', 'source'])
    span = (S.btjd.max() - S.btjd.min()) / 365.25
    if len(S) < 4 or span < 1: continue
    def fit(deg, D):
        x = (D.btjd.values - 3000) / 1000; ww = D.err_min.values ** -2
        p = np.polyfit(x, D.oc_min.values, deg, w=np.sqrt(ww)); r = D.oc_min.values - np.polyval(p, x)
        return float(np.sum(r ** 2 * ww)), len(D) - deg - 1, p
    c1, d1, _ = fit(1, S); c2, d2, p2 = fit(2, S) if len(S) >= 4 else (np.nan, 0, None)
    # lone: drop worst sector
    r1 = []
    for i in range(len(S)):
        cc, dd, _ = fit(1, S.drop(S.index[i])); r1.append(cc / max(dd, 1))
    lone = (c1 / d1 > 4) and (min(r1) < 2)
    # secondaries
    corr_ps, diff_rng, com_rng, nboth = np.nan, np.nan, np.nan, 0
    if h.tic in sepj:
        J = pd.DataFrame([(r['sector'], r['tmid'], r['p'][0] * 1440, r['p'][1] * 1440, r['s'][0] * 1440, r['s'][1] * 1440) for r in sepj[h.tic]],
                         columns=['sector', 'btjd', 'p', 'ep', 's', 'es'])
        J = J[(J.ep < 15) & (J.es < 15)]
        if len(J) >= 3:
            # remove each kind's own line so that a period error in the template does not count
            for k in ('p', 's'):
                x = (J.btjd - 3000) / 1000; ww = J['e' + k] ** -2
                J[k + 'r'] = J[k] - np.polyval(np.polyfit(x, J[k], 1, w=np.sqrt(ww)), x)
            nboth = len(J)
            if J.pr.std() > 0 and J.sr.std() > 0: corr_ps = float(np.corrcoef(J.pr, J.sr)[0, 1])
            com_rng = float(J.pr.max() - J.pr.min()); dd_ = J.sr - J.pr; diff_rng = float(dd_.max() - dd_.min())
            for _, r in J.iterrows():
                secrows.append(dict(review_id=h.review_id, tic=h.tic, sector=int(r.sector), btjd=round(r.btjd, 3), pri_shift_min=round(r.p, 2), pri_err=round(r.ep, 2), sec_shift_min=round(r.s, 2), sec_err=round(r.es, 2)))
    rows.append(dict(review_id=h.review_id, tic=h.tic, P=float(c[1]), depth_ppt=h.depth_ppt, tmag=h.tess_mag, n_sectors=len(S), n_events=len(ev), span_yr=round(span, 2),
                     range_min=round(S.oc_min.max() - S.oc_min.min(), 2), median_err_min=round(S.err_min.median(), 2),
                     chi2_line=round(c1, 1), dof_line=d1, p_line=C2.sf(c1, d1), chi2_quad=round(c2, 1), dof_quad=d2,
                     quad_min=round(float(p2[0]), 2) if p2 is not None else np.nan, lone=lone, n_both=nboth,
                     corr_pri_sec=round(corr_ps, 2) if np.isfinite(corr_ps) else np.nan,
                     pri_range_min=round(com_rng, 2) if np.isfinite(com_rng) else np.nan,
                     diff_range_min=round(diff_rng, 2) if np.isfinite(diff_rng) else np.nan,
                     dr4=h.dr4_solution))
    for _, r in S.iterrows():
        secrows.append(dict(review_id=h.review_id, tic=h.tic, sector=int(r.sector), btjd=round(r.btjd, 3), oc_min=round(r.oc_min, 2), err_min=round(r.err_min, 2), n=int(r.n), source=r.source))

R = pd.DataFrame(rows).sort_values('p_line')
R.to_csv(os.path.join(HERE, 'additions-etv-sweep.csv'), index=False, float_format='%.6g')
pd.DataFrame(secrows).to_csv(os.path.join(HERE, 'additions-etv-sectors.csv'), index=False)
print(f'{len(host)} additions; {len(R)} with >= 4 sectors over >= 1 yr; median sectors {R.n_sectors.median():.0f}, span {R.span_yr.median():.1f} yr, sector error {R.median_err_min.median():.2f} min')
rr = R.chi2_line / R.dof_line
for lim in (2, 4, 10): print(f'  reduced chi2 of a line > {lim}: {(rr > lim).sum()}')
print(f'  p < 1e-6 and not a lone sector: {((R.p_line < 1e-6) & ~R.lone).sum()};  lone-sector excess: {R.lone.sum()}')
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 200)
K = R[(R.p_line < 1e-6) & ~R.lone]
print(K[['review_id', 'tic', 'P', 'depth_ppt', 'tmag', 'n_sectors', 'span_yr', 'range_min', 'median_err_min', 'chi2_line', 'dof_line', 'chi2_quad', 'n_both', 'corr_pri_sec', 'pri_range_min', 'diff_range_min', 'dr4']].to_string(index=False))
