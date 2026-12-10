"""Join the 855-row secondary-eclipse fits (e cos w, e sin w per host row) to every Gaia DR4
spectroscopic two-body orbit for the same source, and set the two e cos w values side by side.

    python join.py <eba-clone root> <out.csv>

DR4 rows are read from the local slim NssTwoBodyOrbit parquet by DR3 source_id; an id DR4
renumbered comes back as no row, not as an error. Component-swap and excluded sources from
ESA's known-issues lists are flagged. e cos w from DR4 carries first-order propagated error
from eccentricity_error and arg_periastron_error (independent, as published).
"""
import os, sys
import numpy as np, pandas as pd, pyarrow.parquet as pq, pyarrow.compute as pc, pyarrow as pa

root, out = sys.argv[1], sys.argv[2]
E = pd.read_csv(os.path.join(root, 'reviews/duet-findings/host-table/earthshine-pop-results-855.csv')).drop_duplicates('review_id')
H = pd.read_csv(os.path.join(root, 'reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv'))
E = E.merge(H[['review_id', 'gaia_dr3']], on='review_id', how='left')
ids = pa.array(E.gaia_dr3.dropna().astype('int64').unique())

nss = r'C:/Home/sky/data/gaia-dr4-nss/'
t = pq.read_table(nss + 'nss_two_body_orbit_slim.parquet', filters=[('source_id', 'in', ids)]).to_pandas()
t = t[t.semi_amplitude_primary.notna()]          # spectroscopic solutions only

def known(name):
    d = nss + 'known-issues/' + name
    s = set()
    for dp, _, fns in os.walk(d):
        for fn in fns:
            if fn.endswith('.csv'):
                s |= set(pd.read_csv(os.path.join(dp, fn)).source_id.astype('int64'))
    assert s, d
    return s
swap, excl = known('NSSEclipsingSpectroSBxComponentSwap'), known('NSSEclipsingSpectroSBxExcludedSrcs')

t = t.rename(columns={'source_id': 'gaia_dr3'})
J = E.merge(t, on='gaia_dr3', how='inner')
w = np.radians(J.arg_periastron); sw = np.radians(J.arg_periastron_error)
J['ecosw_dr4'] = J.eccentricity * np.cos(w)
J['ecosw_dr4_err'] = np.hypot(np.cos(w) * J.eccentricity_error, J.eccentricity * np.sin(w) * sw)
J['P_ratio'] = J.period / J.P_d


def sec_phase(e, w):
    """Secondary-minus-primary phase at i = 90 deg (Sterne): 0.5 + [atan(e cos w / sqrt(1-e^2))
    + e cos w sqrt(1-e^2) / (1 - e^2 sin^2 w)] / pi."""
    c, s, r = e * np.cos(w), e * np.sin(w), np.sqrt(1 - e ** 2)
    return 0.5 + (np.arctan(c / r) + c * r / (1 - s ** 2)) / np.pi


rng = np.random.default_rng(1)
pred, perr = [], []
for e, de, wd, dwd in zip(J.eccentricity, J.eccentricity_error, J.arg_periastron, J.arg_periastron_error):
    pred.append(sec_phase(e, np.radians(wd)))
    ee = np.clip(e + de * rng.standard_normal(4000), 0, 0.99)
    ww = np.radians(wd + dwd * rng.standard_normal(4000))
    q = np.percentile(sec_phase(ee, ww), [16, 84])
    perr.append((q[1] - q[0]) / 2)
J['sec_phase_pred_dr4'] = np.round(pred, 4)
J['sec_phase_pred_err'] = np.round(perr, 4)
# a measured star opposite to the one eclipsed at primary turns w by 180 deg, phase -> 1 - phase
d1 = J.sec_phase - J.sec_phase_pred_dr4
d2 = J.sec_phase - (1 - J.sec_phase_pred_dr4)
J['dphase_best'] = np.where(d1.abs() <= d2.abs(), d1, d2).round(4)
J['dphase_branch'] = np.where(d1.abs() <= d2.abs(), 'same', 'flipped')
J['z_phase_dr4err'] = (J.dphase_best / J.sec_phase_pred_err).round(2)
J['z_abs_dr4err'] = (J.ecosw.abs() - J.ecosw_dr4.abs()) / J.ecosw_dr4_err
J['eccentric_ecl'] = J.sec_real & (J.ecosw.abs() > 0.031)
J['esa_swap_list'] = J.gaia_dr3.isin(swap)
J['esa_excluded_list'] = J.gaia_dr3.isin(excl)
cols = ['review_id', 'tic', 'gaia_dr3', 'P_d', 'sec_real', 'sec_phase', 'ecosw', 'esinw', 'sec_snr', 'eccentric_ecl',
        'solution_type', 'period', 'period_error', 'P_ratio', 'eccentricity', 'eccentricity_error',
        'arg_periastron', 'arg_periastron_error', 't_periastron', 't_periastron_error',
        'semi_amplitude_primary', 'semi_amplitude_primary_error', 'semi_amplitude_secondary',
        'semi_amplitude_secondary_error', 'ecosw_dr4', 'ecosw_dr4_err', 'z_abs_dr4err', 'sec_phase_pred_dr4', 'sec_phase_pred_err', 'dphase_best', 'dphase_branch', 'z_phase_dr4err', 'gof', 'significance',
        'rv_n_good_obs_primary', 'esa_swap_list', 'esa_excluded_list']
J[cols].sort_values(['eccentric_ecl', 'review_id'], ascending=[False, True]).to_csv(out, index=False)
print(f"host rows {len(E)}, with DR3 id {E.gaia_dr3.notna().sum()}; spectroscopic DR4 orbit rows {len(J)} "
      f"for {J.review_id.nunique()} host rows; eccentric-eclipse rows among them {J[J.eccentric_ecl].review_id.nunique()} "
      f"of {(E.sec_real & (E.ecosw.abs() > 0.031)).sum()}")
print(J.solution_type.value_counts().to_string())
print(J[J.eccentric_ecl][['review_id', 'P_d', 'P_ratio', 'ecosw', 'ecosw_dr4', 'z_abs_dr4err', 'sec_phase', 'sec_phase_pred_dr4', 'dphase_best', 'z_phase_dr4err', 'dphase_branch']].to_string(index=False))
