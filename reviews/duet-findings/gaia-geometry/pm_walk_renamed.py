"""Revises the proper-motion walk's new third-body candidates (pm-walk-candidates.csv) with the house's DR4 counterpart
check (Earthshine, December 22): of the 35 loud rows whose DR4 source id differs from DR3's, 30 are DR4's own probable match
for the DR3 source (same star, new id; dG <= 0.14), and their higher walk rate comes from their higher RUWE, not from the new
id (at matched RUWE, renamed and kept-id rows are loud at like rates). Five are not the same star:
  R1379 and R918: DR4 kept only a faint SEAPipe component; the bright parent (in all_source_astrometry, not gaia_source)
     gives a walk chi2 of 4.1 and 19.9 (no frame correction, no inflation), below the cut of 23;
  R1096: the parent gives chi2 80, but its DR4 solution is poor; R739: no usable DR4 row;
  R1802: DR3's target id is a phantom; the host is DR3/DR4 4579312552116694528 (walk not yet recomputed).
Rows with SEAPipe astrometry (dr4-seapipe-origin.csv) are flagged: their walk can come from resolving a companion."""
import os, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
F = pd.read_csv(os.path.join(HERE, 'pm-walk-candidates.csv'))
sea = pd.read_csv(os.path.join(HERE, 'dr4-seapipe-origin.csv'))
sea = set(sea[sea.astrometry_origin == 'gaia_source_environment'].row_id)
NOT_SAME = {'R1379': 'parent walk chi2 4.1', 'R918': 'parent walk chi2 19.9', 'R1096': 'poor DR4 solution', 'R739': 'no usable DR4 row', 'R1802': 'phantom DR3 id; host to recompute'}
F['seapipe'] = F.row_id.isin(sea)
F['same_star'] = ~F.row_id.isin(NOT_SAME)
F['note'] = F.row_id.map(NOT_SAME).fillna('')
known = F.acc | F.outer | F.timing | F.bit11
N = F[~known].copy()
N['candidate'] = N.same_star & ~(N.dG.abs() > 0.3)
print(f'walk-loud rows with no other companion sign: {len(N)}; renamed {N.renamed.sum()} (same star {(N.renamed & N.same_star).sum()}); '
      f'not the same star: {", ".join(f"{k} ({v})" for k, v in NOT_SAME.items() if k in set(N.row_id))}')
C = N[N.candidate]
print(f'candidates: {len(C)} (was {N.clean.sum()} with every renamed row set aside); {(C.confidence == "confirmed").sum()} confirmed; '
      f'SEAPipe astrometry {C.seapipe.sum()} ({", ".join(C[C.seapipe].row_id)})')
back = C[C.renamed]
print(f'\nrenamed rows that return ({len(back)}), not in the house epoch test of the 82:')
pd.set_option('display.width', 200)
print(back[['row_id', 'confidence', 'tic', 'dr4_source_id', 'eclipse_period_d', 'g', 'dG', 'dr4_ruwe', 'chi2_corrected', 'swept', 'seapipe']].to_string(index=False))
F.to_csv(os.path.join(HERE, 'pm-walk-candidates-revised.csv'), index=False)

# eclipse times of the 23 that return: sector-mean primary O-C from the sweeps or timing/epoch_accel_timing.py renamed
import glob, numpy as np
from scipy import stats
TIM = os.path.join(HERE, '..', 'timing')
S = []
for f in sorted(glob.glob(os.path.join(TIM, '*etv*sectors.csv'))):
    d = pd.read_csv(f)
    if not {'review_id', 'btjd', 'oc_min', 'err_min'} <= set(d.columns): continue
    if 'kind' in d: d = d[d.kind == 'pri']
    d = d[['review_id', 'btjd', 'oc_min', 'err_min']].dropna(); d['src'] = os.path.basename(f); S.append(d)
S = pd.concat(S); out = []
for rid in back.row_id:
    d = S[S.review_id == rid]
    if not len(d): out.append(dict(row_id=rid, n_sectors=0)); continue
    k = d.groupby('src').size().idxmax(); d = d[d.src == k].sort_values('btjd')
    o = dict(row_id=rid, n_sectors=len(d), src=k)
    if len(d) >= 4 and np.ptp(d.btjd) > 365:
        t = (d.btjd.values - 3000)/365.25; y = d.oc_min.values; e = d.err_min.values; W = 1/e**2
        X1 = np.c_[np.ones_like(t), t]; b1 = np.linalg.lstsq(X1*np.sqrt(W)[:, None], y*np.sqrt(W), rcond=None)[0]
        c1 = float(np.sum((y - X1 @ b1)**2*W))
        X = np.c_[np.ones_like(t), t, t*t]; C = np.linalg.inv(X.T @ (X*W[:, None])); b = C @ (X.T @ (y*W))
        c2 = float(np.sum((y - X @ b)**2*W)); sc = max(1, c2/(len(t) - 3)) if len(t) > 3 else 1
        o.update(span_yr=round(np.ptp(t), 1), line_p=float('%.2g' % stats.chi2.sf(c1, len(t) - 2)), tau2=round(2*b[2], 2), tau2_err=round(2*np.sqrt(C[2, 2]*sc), 2))
        o['z'] = round(abs(o['tau2'])/o['tau2_err'], 1)
    out.append(o)
O = pd.DataFrame(out)
print(f'\neclipse times of the returning rows (>= 4 sectors over > 1 yr: {O.z.notna().sum()} of {len(O)}):')
print(O.to_string(index=False))
print(f'line p < 1e-3: {", ".join(O[O.line_p < 1e-3].row_id)}; curvature > 4 sigma: {", ".join(O[O.z > 4].row_id)}')
