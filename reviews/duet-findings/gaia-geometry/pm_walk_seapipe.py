"""Catalogue sources whose Gaia DR4 astrometry comes from the Source Environment Analysis (SEAPipe) rather than AGIS
(astrometric_params 31, astrometry_origin gaia_source_environment: dr4-seapipe-origin.csv, house export). DR4 fitted such a
source jointly with a resolved companion, so its DR3-to-DR4 proper-motion change compares DR3's photocentre with DR4's
resolved primary and can come from the resolution alone. This script (1) repeats the walk's statistics with those sources
set aside, and (2) lists the companions DR4 resolved (dr4-seapipe-companions.csv: separation, SEAPipe G, parallax and proper
motion; SEAPipe photometry is flagged unreliable and its secondary astrometry is worse behaved, so 'comoving' is a pointer).
Projected separation = sep / primary parallax."""
import os, numpy as np, pandas as pd
from scipy.stats import fisher_exact
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
cat = pd.read_csv(os.path.join(ROOT, 'catalogue/systems-table.csv'))
w = pd.read_csv(os.path.join(HERE, 'pm-walk-corrected.csv'))
m = cat.merge(w, on='gaia_dr3_source_id', how='inner').drop_duplicates('row_id')
org = pd.read_csv(os.path.join(HERE, 'dr4-seapipe-origin.csv'))
sea = set(org[org.astrometry_origin == 'gaia_source_environment'].row_id)
m['seapipe'] = m.row_id.isin(sea)
m['renamed'] = m.dr4_source_id != m.gaia_dr3_source_id
m['dG'] = (m.g - m.gaia_g_mag)
m['clean'] = ~m.renamed & ~(m.dG.abs() > 0.3)
m['loud'] = m.chi2_corrected >= 23
m['P'] = m.gaia_orbit_period_d.fillna(m.eclipse_period_d)
print(f'walk sources {len(m)}; SEAPipe astrometry {m.seapipe.sum()} (code 31 in DR4: {(m.dr4_astrometric_params == 31).sum()})')
s, ns = m[m.seapipe], m[~m.seapipe]
print(f'loud (chi2 >= 23): SEAPipe {s.loud.sum()}/{len(s)} ({s.loud.mean():.0%}), others {ns.loud.sum()}/{len(ns)} ({ns.loud.mean():.0%}); '
      f'Fisher p {fisher_exact([[s.loud.sum(), (~s.loud).sum()], [ns.loud.sum(), (~ns.loud).sum()]], alternative="greater")[1]:.1e}')
print(f'SEAPipe among renamed: {(s.renamed).sum()}; SEAPipe with |dG| > 0.3: {(s.dG.abs() > 0.3).sum()}; clean SEAPipe {s.clean.sum()}')
NOT_SAME = {'R1379', 'R918', 'R1096', 'R739', 'R1802'}   # house counterpart check (pm_walk_renamed.py)
m['same'] = ~m.row_id.isin(NOT_SAME) & ~(m.dG.abs() > 0.3)
for lab, mm in (('as published (clean rows)', m[m.clean]), ('SEAPipe set aside (clean rows)', m[m.clean & ~m.seapipe]),
                ('renamed same-star rows kept, SEAPipe set aside', m[m.same & ~m.seapipe])):
    a = mm[mm.P < 3]; b = mm[(mm.P >= 3) & (mm.P < 30)]
    p = fisher_exact([[a.loud.sum(), (~a.loud).sum()], [b.loud.sum(), (~b.loud).sum()]], alternative='greater')[1]
    print(f'{lab}: P < 3 d {a.loud.sum()}/{len(a)} ({a.loud.mean():.1%}), 3-30 d {b.loud.sum()}/{len(b)} ({b.loud.mean():.1%}), Fisher p {p:.1e}; '
          f'P < 1 d {mm[mm.P < 1].loud.mean():.0%} of {(mm.P < 1).sum()}')
print(f'SEAPipe by inner period: < 3 d {(s.P < 3).sum()} of {len(s)} ({(s.P < 3).mean():.0%}); all walk rows {(m.P < 3).mean():.0%}')
# the timing link with SEAPipe set aside
TIM = os.path.join(ROOT, 'reviews/duet-findings/timing')
S = pd.concat([pd.read_csv(os.path.join(TIM, f)) for f in ('additions-etv-sweep.csv', 'additions-dec20-etv-sweep.csv')])
S['depart'] = (S.p_line < 1e-3) & ~S.lone.astype(str).str.lower().eq('true')
J = S.merge(m[['row_id', 'loud', 'seapipe']], left_on='review_id', right_on='row_id')
for lab, jj in (('all', J), ('SEAPipe set aside', J[~J.seapipe])):
    a = (jj.depart & jj.loud).sum(); b = jj.depart.sum(); c = (~jj.depart & jj.loud).sum(); d = (~jj.depart).sum()
    OR, p = fisher_exact([[a, b - a], [c, d - c]], alternative='greater')
    print(f'timing link, additions ({lab}): departures loud {a}/{b}, steady loud {c}/{d}; odds ratio {OR:.1f}, p {p:.1e}')
# the resolved companions
E = pd.read_csv(os.path.join(HERE, 'dr4-seapipe-companions.csv'))
E['proj_au'] = (E.companion_sep_mas/E.primary_parallax).round(0)
E['comoving'] = (E.dpm.abs() < 2) & (E.dplx.abs() < 1)
E = E.merge(cat[['row_id', 'eclipse_period_d', 'confidence', 'gaia_orbit_period_d', 'gaia_g_mag']], on='row_id', how='left').merge(m[['row_id', 'loud']], on='row_id', how='left')
# do the resolved companions favour the closest pairs? rate of a SEAPipe companion by inner period among all catalogue rows, in G bins
C = cat.drop_duplicates('row_id').copy(); C['P'] = C.gaia_orbit_period_d.fillna(C.eclipse_period_d); C['sp'] = C.row_id.isin(E.row_id)
a = C[C.P < 3]; b = C[(C.P >= 3) & (C.P < 30)]
print(f'\nrows with a SEAPipe companion: P < 3 d {a.sp.sum()}/{len(a)} ({a.sp.mean():.2%}), 3-30 d {b.sp.sum()}/{len(b)} ({b.sp.mean():.2%}); '
      f'Fisher p {fisher_exact([[a.sp.sum(), (~a.sp).sum()], [b.sp.sum(), (~b.sp).sum()]], alternative="greater")[1]:.1e}')
for lo, hi in ((0, 11.5), (11.5, 12.5), (12.5, 13.5), (13.5, 30)):
    x = a[(a.gaia_g_mag >= lo) & (a.gaia_g_mag < hi)]; y = b[(b.gaia_g_mag >= lo) & (b.gaia_g_mag < hi)]
    print(f'  G {lo}-{hi}: < 3 d {x.sp.sum()}/{len(x)} ({x.sp.mean():.1%}), 3-30 d {y.sp.sum()}/{len(y)} ({y.sp.mean():.1%})')
EE = E[E.comoving]; print(f'comoving only: P < 3 d {a.row_id.isin(EE.row_id).sum()}/{len(a)}, 3-30 d {b.row_id.isin(EE.row_id).sum()}/{len(b)}; '
      f'Fisher p {fisher_exact([[a.row_id.isin(EE.row_id).sum(), len(a) - a.row_id.isin(EE.row_id).sum()], [b.row_id.isin(EE.row_id).sum(), len(b) - b.row_id.isin(EE.row_id).sum()]], alternative="greater")[1]:.1e}')
print(f'SEAPipe rows by catalogue confidence: {E.confidence.value_counts(dropna=False).to_dict()}')
pd.set_option('display.width', 220)
cols = ['row_id', 'confidence', 'eclipse_period_d', 'companion_sep_mas', 'proj_au', 'dG', 'dplx', 'dpm', 'comoving', 'chi2_corrected']
print(f'\nSEAPipe companions: {len(E)} rows; separation {E.companion_sep_mas.min():.0f}-{E.companion_sep_mas.max():.0f} mas (median {E.companion_sep_mas.median():.0f}); '
      f'projected {E.proj_au.min():.0f}-{E.proj_au.max():.0f} au (median {E.proj_au.median():.0f}); dG median {E.dG.median():.1f}')
cm = E.dropna(subset=['dpm', 'dplx'])
print(f'comoving at face value (|dpm| < 2 mas/yr, |dplx| < 1 mas): {cm.comoving.sum()} of {len(cm)}; loud walk among comoving {cm[cm.comoving].loud.mean():.0%}, others {cm[~cm.comoving].loud.mean():.0%}')
print(E.sort_values('companion_sep_mas')[cols].to_string(index=False))
E[cols + ['companion_source_id', 'companion_g', 'primary_parallax']].to_csv(os.path.join(HERE, 'pm-walk-seapipe.csv'), index=False)
