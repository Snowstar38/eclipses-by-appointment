"""Gaia DR4 epoch-astrometry accelerations of the 82 clean proper-motion-walk candidates (house, run82: errata's
epochbatch.py, epoch-acceleration-82.csv) against their eclipse times. These rows were timed and found steady (a line fits
their sector-mean O-C at p > 1e-3) or never timed, so the eclipse times are selected to be quiet; the test asks whether
that quietness is still consistent with the third body Gaia sees pulling the eclipsing pair itself.

Sky acceleration a (mas/yr^2) at parallax plx is a/plx au/yr^2; along the line of sight the same pull curves the O-C by
tau'' = 8.317 a/plx min/yr^2. For each row timed in >= 4 sectors over > 1 yr, a weighted parabola through its sector-mean
primary O-C gives tau''_los (errors scaled by the reduced chi2 when above 1). Then, keeping the row's own sector epochs and
errors, 4,000 draws of the third body's direction give the LOS curvature a steady row would show:
  coplanar: the pull lies in an edge-on plane at a uniform orbital angle phi (LOS/sky = tan phi);
  isotropic: the pull's direction is uniform on the sphere (LOS/sky = cot theta, cos theta uniform);
each draw adds Gaussian noise at the sector errors, is kept only if a line passes the sweeps' departure test (chi2 of a line
p > 1e-3), and the kept draws give the distribution of |tau''_los|/sigma to set the observed value against (p_low: the
fraction of kept draws with a curvature as small as observed). A row whose eclipses sat on another star (a blend) would show
tau''_los = 0 whatever Gaia sees. Gaia's window (2014.6-2020.1) and TESS's (2018-2026) overlap only in part; a pull that
turns within a few years makes the two disagree without a blend."""
import os, sys, glob, numpy as np, pandas as pd
from scipy import stats
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
TIM = os.path.join(ROOT, 'reviews/duet-findings/timing')
A = pd.read_csv(os.path.join(HERE, 'epoch-acceleration-82.csv'))
S = []
for f in sorted(glob.glob(os.path.join(TIM, '*etv*sectors.csv'))):
    d = pd.read_csv(f)
    if not {'review_id', 'btjd', 'oc_min', 'err_min'} <= set(d.columns): continue
    if 'kind' in d: d = d[d.kind == 'pri']
    d = d[['review_id', 'btjd', 'oc_min', 'err_min']].dropna(); d['src'] = os.path.basename(f); S.append(d)
S = pd.concat(S)
def design(t): return np.vstack([np.ones_like(t), t, t*t]).T
def parab(t, y, e):
    X = design(t); W = 1/e**2; C = np.linalg.inv(X.T @ (X*W[:, None])); b = C @ (X.T @ (y*W))
    chi = float(np.sum((y - X @ b)**2*W)); dof = len(t) - 3; sc = max(1.0, chi/dof) if dof > 0 else 1.0
    return 2*b[2], 2*np.sqrt(C[2, 2]*sc), C
def line_p(t, y, e):
    X = design(t)[:, :2]; W = 1/e**2; b = np.linalg.solve(X.T @ (X*W[:, None]), X.T @ (y*W))
    return stats.chi2.sf(float(np.sum((y - X @ b)**2*W)), len(t) - 2)
rng = np.random.default_rng(20261222)
rows = []
for _, r in A.iterrows():
    d = S[S.review_id == r.row_id]
    if len(d) and d.src.nunique() > 1:
        k = d.groupby('src').size().idxmax(); d = d[d.src == k]
    out = dict(row_id=r.row_id, tier=r.tier, acc_sigma=r.acc_sigma, acc_mas_yr2=r.acc_mod, plx=r.parallax, seapipe=r.seapipe, n_sectors=len(d))
    sky = 8.317*r.acc_mod/r.parallax; out['tau2_sky'] = round(sky, 2)
    if len(d) >= 4 and np.ptp(d.btjd) > 365:
        t = (d.btjd.values - 3000)/365.25; y = d.oc_min.values; e = d.err_min.values
        los, los_e, _ = parab(t, y, e)
        out.update(src=d.src.iloc[0], span_yr=round(np.ptp(t), 2), tau2_los=round(los, 2), tau2_los_err=round(los_e, 2),
                   z_los=round(abs(los)/los_e, 2), line_p=float('%.3g' % line_p(t, y, e)),
                   ratio_3sig=round((abs(los) + 3*los_e)/sky, 3))
        tc = t - t.mean()
        for model in ('coplanar', 'isotropic'):
            n = 4000; skyd = sky*(1 + rng.normal(0, 1/r.acc_sigma, n))
            if model == 'coplanar':
                phi = rng.uniform(0, np.pi/2, n); ratio = np.tan(phi)
            else:
                ct = rng.uniform(0, 1, n); ratio = ct/np.sqrt(1 - ct**2 + 1e-12)
            tl = skyd*ratio*rng.choice([-1, 1], n)
            zs, kept, tk_kept = [], 0, []
            sel = r.tier == 2   # rows the sweeps found steady; rows timed only here (tier 3) carry no selection
            for j in range(n):
                yy = 0.5*tl[j]*tc**2 + rng.normal(0, e)
                if sel and line_p(t, yy, e) < 1e-3: continue
                kept += 1; c, ce, _ = parab(t, yy, e); zs.append(abs(c)/ce); tk_kept.append(tl[j])
            zs = np.array(zs)
            # likelihood of the measured curvature: eclipses on the accelerating star (mean over kept draws) or on another star (0)
            tk = np.array(tk_kept)
            out[f'L_star_{model}'] = float(np.mean(stats.norm.pdf(los, tk, los_e))) if kept else np.nan
            out['L_blend'] = float(stats.norm.pdf(los, 0, los_e))
            out[f'keep_{model}'] = round(kept/n, 3)
            out[f'p_low_{model}'] = round(float(np.mean(zs <= out['z_los'])), 3) if kept else np.nan
            out[f'p_high_{model}'] = round(float(np.mean(zs >= out['z_los'])), 3) if kept else np.nan
    rows.append(out)
R = pd.DataFrame(rows)
# tier 1 rows (R1081, R2067, R1137) were picked for their curving times, so the steady-row simulation does not apply to them
b = R[R.row_id == 'R1137'].iloc[0]
lim = 8.317*(A[A.row_id == 'R1137'].acc_mod.iloc[0] + 3*A[A.row_id == 'R1137'].acc_mod.iloc[0]/A[A.row_id == 'R1137'].acc_sigma.iloc[0])/b.plx
R.to_csv(os.path.join(HERE, 'pm-walk-accel-los.csv'), index=False)
pd.set_option('display.width', 250)
T = R.dropna(subset=['tau2_los']).sort_values('acc_sigma', ascending=False)
print(f'R1137: tau2_los {b.tau2_los} +- {b.tau2_los_err} min/yr^2 against a sky limit (3 sigma) of {lim:.2f}: LOS/sky > {(b.tau2_los - 3*b.tau2_los_err)/lim:.0f}')
print(f'{len(R)} candidates; timed in >= 4 sectors over > 1 yr: {len(T)}; at >= 5 sigma in Gaia: {(T.acc_sigma >= 5).sum()}')
print(T[['row_id', 'tier', 'acc_sigma', 'tau2_sky', 'tau2_los', 'tau2_los_err', 'z_los', 'line_p', 'ratio_3sig', 'n_sectors', 'span_yr',
         'keep_coplanar', 'p_low_coplanar', 'p_high_coplanar', 'p_low_isotropic', 'p_high_isotropic', 'src']].to_string(index=False))
for lab, U in (('timed and steady (tier 2)', T[T.tier == 2]), ('tier 2 at >= 5 sigma in Gaia', T[(T.tier == 2) & (T.acc_sigma >= 5)]),
               ('timed here (tier 3)', T[T.tier == 3]), ('tier 3 at >= 5 sigma in Gaia', T[(T.tier == 3) & (T.acc_sigma >= 5)]),
               ('tiers 2+3 at >= 5 sigma', T[(T.tier > 1) & (T.acc_sigma >= 5)])):
    print(f'\n{lab} ({len(U)}): LOS curvature > 3 sigma in {(U.z_los > 3).sum()}; ratio_3sig < 0.3 in {(U.ratio_3sig < 0.3).sum()}')
    for m in ('coplanar', 'isotropic'):
        p = U[f'p_low_{m}'].dropna().clip(1e-3, 1)
        fis = stats.chi2.sf(-2*np.sum(np.log(p)), 2*len(p))
        ph = U[f'p_high_{m}'].dropna()
        print(f'  {m}: rows with p_high < 0.05 (curving more than the Gaia pull allows): {(ph < 0.05).sum()} {list(U[U[f"p_high_{m}"] < 0.05].row_id)}')
        print(f'  {m}: rows with p_low < 0.05: {(p < 0.05).sum()} (expect {0.05*len(p):.1f}); Fisher combined p {fis:.3g}; '
              f'mean kept fraction {U[f"keep_{m}"].mean():.2f} (share of third-body directions a steady row allows)')

# what share of the Gaia accelerators have their eclipses on another star? mixture fit over the timed rows of tiers 2 and 3
print('\nmixture fit, eclipses on another star (LOS curvature 0) with share f, else on the accelerating star:')
for lab, U in (('tiers 2+3, all timed', T[T.tier > 1]), ('tiers 2+3 at >= 5 sigma', T[(T.tier > 1) & (T.acc_sigma >= 5)])):
    for m in ('coplanar', 'isotropic'):
        Ls, Lb = U[f'L_star_{m}'].values, U.L_blend.values
        fs = np.linspace(0, 1, 1001); ll = np.array([np.sum(np.log(f*Lb + (1 - f)*Ls + 1e-300)) for f in fs])
        best = fs[ll.argmax()]; ok = fs[ll >= ll.max() - 1.92]
        print(f'  {lab} ({len(U)}), {m}: f = {best:.2f} (95%: {ok.min():.2f}-{ok.max():.2f}); dlnL f=0 vs best {ll.max() - ll[0]:.2f}')
    U = U.assign(BF_blend=(U.L_blend/U.L_star_coplanar).round(2))
    print('  rows with blend/star likelihood ratio > 10 (coplanar): ' + ', '.join(f'{r.row_id} ({r.BF_blend:g})' for _, r in U[U.BF_blend > 10].iterrows()))

# a walk no orbit can make: over Gaia's overlapping windows (DR3 2014.6-2017.4, DR4 2014.6-2020.1, mid-times 1.37 yr apart)
# a slow pull changes the proper motion by about |a| x 1.37 yr; a change many times that with a small measured acceleration
# points to a changed source (counterpart, blend, resolution) rather than motion
W = pd.read_csv(os.path.join(HERE, 'pm-walk-corrected.csv'))
cat = pd.read_csv(os.path.join(ROOT, 'catalogue/systems-table.csv'))[['row_id', 'gaia_dr3_source_id']]
Q = A.merge(cat, on='row_id').merge(W[['gaia_dr3_source_id', 'dpmra_corrected', 'dpmdec_corrected']], on='gaia_dr3_source_id')
Q['dpm'] = np.hypot(Q.dpmra_corrected, Q.dpmdec_corrected)
Q['walk_over_pull'] = (Q.dpm/(1.37*(Q.acc_mod + 3*Q.acc_mod/Q.acc_sigma.clip(lower=0.3)))).round(1)
q = Q[Q.walk_over_pull > 5].sort_values('walk_over_pull', ascending=False)
print(f'\nwalk more than 5x what the measured acceleration (+3 sigma) can make over 1.37 yr: {len(q)} of {len(Q)}')
print(q[['row_id', 'dpm', 'acc_mod', 'acc_sigma', 'dr4_ruwe', 'seapipe', 'walk_over_pull']].round(3).to_string(index=False))
