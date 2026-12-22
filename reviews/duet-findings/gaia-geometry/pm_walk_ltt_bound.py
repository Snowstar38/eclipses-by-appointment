"""For the catalogue sources whose Gaia DR4 epoch astrometry accelerates (house epoch scan), the eclipse times bound the
same third body's pull along the line of sight. Sky acceleration a (mas/yr^2) at parallax plx is a/plx au/yr^2; along the
line of sight that would curve the eclipse O-C by tau'' = 8.317 a/plx min/yr^2. A weighted parabola through the sector-mean
primary O-C (Duet's sweeps; errors scaled up by the fit's reduced chi2 when above 1) measures tau''_los. A third body on
an orbit near the eclipsing pair's edge-on plane gives |tau''_los/tau''_sky| < x in (2/pi) arctan(x) of its phases."""
import os, sys, glob, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SCAN = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'epoch-acceleration-scan.csv')
TIM = os.path.join(ROOT, 'reviews/duet-findings/timing')
s = pd.read_csv(SCAN)
cat = pd.read_csv(os.path.join(ROOT, 'catalogue/systems-table.csv'))[['row_id', 'gaia_dr3_source_id', 'eclipse_period_d', 'primary_depth_ppt']]
s = s.merge(cat, left_on='source_id', right_on='gaia_dr3_source_id', how='left')
S = []
for f in glob.glob(os.path.join(TIM, '*etv*sectors.csv')):
    d = pd.read_csv(f)
    if not {'review_id', 'btjd', 'oc_min', 'err_min'} <= set(d.columns): continue
    if 'kind' in d: d = d[d.kind == 'pri']
    d = d[['review_id', 'btjd', 'oc_min', 'err_min']].dropna(); d['src'] = os.path.basename(f); S.append(d)
S = pd.concat(S)
rows = []
for _, r in s.iterrows():
    d = S[S.review_id == r.row_id]
    if len(d) and d.src.nunique() > 1: d = d[d.src == d.src.iloc[0]]
    sky = 8.317*r.acc_mod/r.parallax; sky_e = 8.317*r.acc_mod/r.parallax*np.hypot(1/r.acc_sigma, r.parallax_err/r.parallax)
    out = dict(row_id=r.row_id, source_id=r.source_id, plx=r.parallax, acc_mas_yr2=r.acc_mod, acc_sigma=r.acc_sigma,
               tau2_sky=round(sky, 2), tau2_sky_err=round(sky_e, 2), n_sectors=len(d))
    if len(d) >= 4:
        t = (d.btjd.values - 3000)/365.25; y = d.oc_min.values; e = d.err_min.values
        X = np.vstack([np.ones_like(t), t, t*t]).T; Wt = 1/e**2
        C = np.linalg.inv(X.T @ (X*Wt[:, None])); b = C @ (X.T @ (y*Wt))
        chi = float(np.sum((y - X @ b)**2*Wt)); dof = len(d) - 3
        sc = max(1.0, chi/dof) if dof > 0 else 1.0
        los, los_e = 2*b[2], 2*np.sqrt(C[2, 2]*sc)
        out.update(span_yr=round(np.ptp(t), 2), tau2_los=round(los, 2), tau2_los_err=round(los_e, 2),
                   ratio_3sig=round((abs(los) + 3*los_e)/sky, 3))
        out['phase_frac'] = round(2/np.pi*np.arctan(out['ratio_3sig']), 2)
    rows.append(out)
R = pd.DataFrame(rows).sort_values('ratio_3sig'); R.to_csv(os.path.join(HERE, 'pm-walk-ltt-bound.csv'), index=False)
pd.set_option('display.width', 220)
print(R.to_string(index=False))
t = R.dropna(subset=['ratio_3sig'])
print(f'\n{len(t)} of {len(R)} timed (>= 4 sectors). |tau2_los| at 3 sigma below 0.3 of the sky value in {(t.ratio_3sig < 0.3).sum()}: {", ".join(t[t.ratio_3sig < 0.3].row_id)}')
print(f'expected for third bodies near the pairs\' plane, independent phases: {sum(2/np.pi*np.arctan(0.3) for _ in range(len(t))):.1f} of {len(t)} at that ratio')

# control: the same parabola on every swept row whose proper motion is quiet (walk chi2 < 5) and has no DR4 acceleration
w = pd.read_csv(sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'pm-walk-corrected.csv'))
cat2 = pd.read_csv(os.path.join(ROOT, 'catalogue/systems-table.csv'))[['row_id', 'gaia_dr3_source_id']].merge(w, on='gaia_dr3_source_id')
def curv(d):
    t = (d.btjd.values - 3000)/365.25; y = d.oc_min.values; e = d.err_min.values
    X = np.vstack([np.ones_like(t), t, t*t]).T; Wt = 1/e**2
    C = np.linalg.inv(X.T @ (X*Wt[:, None])); b = C @ (X.T @ (y*Wt))
    chi = float(np.sum((y - X @ b)**2*Wt)); dof = len(d) - 3; sc = max(1.0, chi/dof) if dof > 0 else 1.0
    return 2*b[2], 2*np.sqrt(C[2, 2]*sc)
def zset(ids):
    z = []
    for rid in ids:
        d = S[S.review_id == rid]
        if len(d) and d.src.nunique() > 1: d = d[d.src == d.src.iloc[0]]
        if len(d) >= 4 and np.ptp(d.btjd) > 365:
            c, e = curv(d); z.append(abs(c)/e)
    return np.array(z)
quiet = cat2[(cat2.chi2_corrected < 5) & (cat2.has_dr4_acceleration_solution.fillna(0) == 0)].row_id
loud = cat2[(cat2.chi2_corrected >= 23)].row_id
zq, zl, zs = zset(quiet), zset(loud), zset(t.row_id)
print(f'\nparabola curvature |tau2|/sigma > 4: epoch-accelerating {np.mean(zs > 4):.0%} of {len(zs)}; walk chi2 >= 23 {np.mean(zl > 4):.0%} of {len(zl)}; '
      f'quiet astrometry (walk chi2 < 5, no DR4 acceleration) {np.mean(zq > 4):.0%} of {len(zq)}')
