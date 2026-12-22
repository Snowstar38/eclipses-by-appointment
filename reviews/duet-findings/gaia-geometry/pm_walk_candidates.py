"""Catalogue rows whose Gaia DR3->DR4 proper motion changes (house walk, frame-corrected, chi2 >= 23 for 2 dof), sorted by
what else already shows a third body: a DR4 acceleration solution, a DR4 astrometric outer orbit (period > 10x the
eclipse period), an eclipse-timing departure in Duet's sweeps, the house's epoch-astrometry test. Rows with none are new
third-body candidates. Also checks that the walk is not the inner binary's own orbit (inner period bins)."""
import os, sys, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
WALK = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'pm-walk-corrected.csv')
SCAN = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'epoch-acceleration-scan.csv')
TIM = os.path.join(ROOT, 'reviews/duet-findings/timing')
cat = pd.read_csv(os.path.join(ROOT, 'catalogue/systems-table.csv'))
w = pd.read_csv(WALK)
m = cat.merge(w, on='gaia_dr3_source_id', how='inner').drop_duplicates('row_id')
o = pd.read_csv(os.path.join(ROOT, 'reviews/2026-12-08-errata-run98-asks/dr4-orbits.csv'))
o = o[o.period > 10*o.eclipse_period_d]
outer = set(o.row_id) | set(pd.read_csv(os.path.join(ROOT, 'reviews/duet-findings/triples/dr4-additions-outer-orbits.csv')).row_id)
dep = set()
for f in ('additions-etv-sweep.csv', 'additions-dec20-etv-sweep.csv'):
    d = pd.read_csv(os.path.join(TIM, f)); d = d[(d.p_line < 1e-3) & ~d.lone.astype(str).str.lower().eq('true')]; dep |= set(d.review_id)
for b in ('band05', 'band10', 'band20', 'band30', 'short', 'nodepth', 'untimed', 'shallow'):
    d = pd.read_csv(os.path.join(TIM, f'etv-sweep-{b}.csv'))
    d = d[(d.n_sectors >= 4) & (d.chi2r_lin > 4) & ~d.lone_jump.astype(str).str.lower().eq('true')]; dep |= set(d.review_id)
swept = set()
for f in ('additions-etv-sweep.csv', 'additions-dec20-etv-sweep.csv'): swept |= set(pd.read_csv(os.path.join(TIM, f)).review_id)
for b in ('band05', 'band10', 'band20', 'band30', 'short', 'nodepth', 'untimed', 'shallow'):
    d = pd.read_csv(os.path.join(TIM, f'etv-sweep-{b}.csv')); swept |= set(d[d.n_sectors >= 4].review_id)
scan = set(pd.read_csv(SCAN).source_id)
m['acc'] = m.has_dr4_acceleration_solution.fillna(0).astype(int) == 1
m['outer'] = m.row_id.isin(outer); m['timing'] = m.row_id.isin(dep); m['swept'] = m.row_id.isin(swept)
m['epoch_test'] = m.gaia_dr3_source_id.isin(scan)
m['bit11'] = (m.dr4_astrometric_params.fillna(0).astype(int) & 2048) > 0
# DR4 counterpart checks: a renamed source (DR4 id != DR3 id) or a G that differs from the catalogue's by > 0.3 mag
m['renamed'] = m.dr4_source_id != m.gaia_dr3_source_id
m['dG'] = (m.g - m.gaia_g_mag).round(3)
m['clean'] = ~m.renamed & ~(m.dG.abs() > 0.3)
print(f'DR4 renamed {m.renamed.sum()} of {len(m)}; walk chi2 >= 23 in {(m[m.renamed].chi2_corrected >= 23).mean():.0%} of them against {(m[~m.renamed].chi2_corrected >= 23).mean():.0%} of the rest')
# inner-orbit check: Gaia period bins
P = m.gaia_orbit_period_d.fillna(m.eclipse_period_d)
print('pm chi2 >= 23 by the inner (Gaia or eclipse) period:')
for lo, hi in ((0, 3), (3, 10), (10, 30), (30, 100), (100, 1e5)):
    k = m[(P >= lo) & (P < hi)]
    print(f'  {lo:>5}-{hi:<6g} d: {len(k):5d} rows, {(k.chi2_corrected >= 23).mean():5.1%}; without a DR4 acceleration/orbit/timing flag {(k[~k.acc & ~k.outer & ~k.timing].chi2_corrected >= 23).mean():5.1%}')
F = m[m.chi2_corrected >= 23].copy()
F['known'] = F.acc | F.outer | F.timing | F.bit11
print(f'\n{len(F)} catalogue rows with pm chi2 >= 23: DR4 acceleration {F.acc.sum()}, DR4 outer orbit {F.outer.sum()}, '
      f'astrometry from an NSS solution (bit 11) {F.bit11.sum()}, timing departure {F.timing.sum()}; none of these: {(~F.known).sum()}')
N = F[~F.known]
print(f'  of the {len(N)} new: renamed in DR4 {N.renamed.sum()}, G off the catalogue by > 0.3 mag {(N.dG.abs() > 0.3).sum()}; clean {N.clean.sum()} ({(N.clean & (N.confidence == "confirmed")).sum()} confirmed)')
print(f'  of the {len(N)} new: timing swept and steady {N.swept.sum()}, never swept {(~N.swept).sum()}; in the house epoch test {N.epoch_test.sum()}; confirmed {(N.confidence == "confirmed").sum()}')
print(f'  their DR4 RUWE: median {N.dr4_ruwe.median():.2f}, >= 1.4 in {(N.dr4_ruwe >= 1.4).sum()} of {N.dr4_ruwe.notna().sum()} with a RUWE')
cols = ['row_id', 'confidence', 'tic', 'gaia_dr3_source_id', 'dr4_source_id', 'eclipse_period_d', 'g', 'dG', 'dr4_ruwe', 'chi2_corrected', 'acc', 'outer', 'bit11', 'timing', 'swept', 'epoch_test', 'renamed', 'clean']
F.sort_values('chi2_corrected', ascending=False)[cols].to_csv(os.path.join(HERE, 'pm-walk-candidates.csv'), index=False)
print(N.sort_values('chi2_corrected', ascending=False)[cols].head(40).to_string(index=False))

# the new candidates that the timing sweeps covered: does a parabola through their sector O-C curve?
import glob
S = []
for f in glob.glob(os.path.join(TIM, '*etv*sectors.csv')):
    d = pd.read_csv(f)
    if not {'review_id', 'btjd', 'oc_min', 'err_min'} <= set(d.columns): continue
    if 'kind' in d: d = d[d.kind == 'pri']
    d = d[['review_id', 'btjd', 'oc_min', 'err_min']].dropna(); d['src'] = os.path.basename(f); S.append(d)
S = pd.concat(S); res = []
for rid in N[N.swept & N.clean].row_id:
    d = S[S.review_id == rid]
    if len(d) and d.src.nunique() > 1: d = d[d.src == d.src.iloc[0]]
    if len(d) < 4 or np.ptp(d.btjd) < 365: continue
    t = (d.btjd.values - 3000)/365.25; y = d.oc_min.values; e = d.err_min.values
    X = np.vstack([np.ones_like(t), t, t*t]).T; Wt = 1/e**2
    C = np.linalg.inv(X.T @ (X*Wt[:, None])); b = C @ (X.T @ (y*Wt))
    chi = float(np.sum((y - X @ b)**2*Wt)); dof = len(d) - 3; sc = max(1.0, chi/dof) if dof > 0 else 1.0
    res.append((rid, len(d), round(np.ptp(t), 1), round(2*b[2], 2), round(2*np.sqrt(C[2, 2]*sc), 2)))
res = pd.DataFrame(res, columns=['row_id', 'n_sectors', 'span_yr', 'tau2_min_yr2', 'err'])
res['z'] = (res.tau2_min_yr2/res.err).round(1)
print(f'\nclean new candidates with >= 4 timed sectors over >= 1 yr: {len(res)}; eclipse-time curvature above 4 sigma in {(res.z.abs() > 4).sum()}:')
print(res[res.z.abs() > 4].sort_values('z', key=abs, ascending=False).to_string(index=False))

# do short inner periods carry more tertiaries (Tokovinin 2006)? walk chi2 >= 23 at P < 3 d against 3-30 d, matched in G
from scipy.stats import fisher_exact
m['P'] = P; m = m[m.clean]; m['loud'] = m.chi2_corrected >= 23
print('\n(clean rows only below)')
a = m[m.P < 3]; b = m[(m.P >= 3) & (m.P < 30)]
print(f'\ninner period < 3 d: {a.loud.sum()}/{len(a)} ({a.loud.mean():.1%}); 3-30 d: {b.loud.sum()}/{len(b)} ({b.loud.mean():.1%}); '
      f'Fisher p {fisher_exact([[a.loud.sum(), (~a.loud).sum()], [b.loud.sum(), (~b.loud).sum()]], alternative="greater")[1]:.1e}')
for lo, hi in ((0, 11.5), (11.5, 12.5), (12.5, 13.5), (13.5, 30)):
    x = a[(a.g >= lo) & (a.g < hi)]; y = b[(b.g >= lo) & (b.g < hi)]
    print(f'  G {lo}-{hi}: < 3 d {x.loud.mean():.1%} of {len(x)}, 3-30 d {y.loud.mean():.1%} of {len(y)}')
print('\nfiner inner-period bins (clean rows), and the rate by eclipse depth (a blend or a variability-induced mover would grow with the')
print('light change or with shallow, diluted eclipses):')
for lo, hi in ((0, 1), (1, 2), (2, 3), (3, 5), (5, 10), (10, 20), (20, 50), (50, 100)):
    k = m[(m.P >= lo) & (m.P < hi)]; print(f'  {lo:>3}-{hi:<3} d: {k.loud.mean():5.1%} of {len(k)}')
m['dep'] = pd.to_numeric(m.primary_depth_ppt, errors='coerce')
for lab, k in (('P < 1 d', m[m.P < 1]), ('1-3 d', m[(m.P >= 1) & (m.P < 3)]), ('3-30 d', m[(m.P >= 3) & (m.P < 30)])):
    print(f'  {lab:8s}' + '; '.join(f'depth {a}-{b} ppt {k[(k.dep >= a) & (k.dep < b)].loud.mean():.0%} of {((k.dep >= a) & (k.dep < b)).sum()}' for a, b in ((0, 30), (30, 100), (100, 2000))))
