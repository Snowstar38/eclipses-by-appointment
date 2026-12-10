"""Settle P against 2P for host rows whose period is open, from Gaia DR4 velocity orbits.

    python settle.py <eba-clone root> <out.csv>

A spectroscopic orbit's period is the binary's period, whatever the eclipse dips look
like, so a DR4 orbit with a K1 at the adopted period or at its alternative decides the
row. Ratios are taken against both; a match is within 5 sigma of the DR4 period error
and within 0.5%. DR3 ids that DR4 renumbered return no row.
"""
import sys
import numpy as np, pandas as pd, pyarrow as pa, pyarrow.parquet as pq

root, out = sys.argv[1], sys.argv[2]
H = pd.read_csv(f'{root}/reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv')
H = H[H.gaia_dr3.notna()].copy()
H['gaia_dr3'] = H.gaia_dr3.astype('int64')
openp = H.period_resolution.fillna('').str.contains('open') | H.period_alternative_days.notna()
ids = pa.array(H.gaia_dr3.unique())
t = pq.read_table('C:/Home/sky/data/gaia-dr4-nss/nss_two_body_orbit_slim.parquet',
                  filters=[('source_id', 'in', ids)]).to_pandas()
t = t[t.semi_amplitude_primary.notna()].rename(columns={'source_id': 'gaia_dr3'})
J = H[['review_id', 'tic', 'gaia_dr3', 'physical_tier', 'adopted_period_days', 'period_alternative_days',
       'period_resolution']].assign(open_period=openp).merge(t, on='gaia_dr3')


def match(p):
    d = (J.period - p).abs()
    return (d < 5 * J.period_error.fillna(np.inf)) & (d / p < 0.005)


J['at_adopted'] = match(J.adopted_period_days)
J['at_alternative'] = match(J.period_alternative_days)
J['at_2x_adopted'] = match(2 * J.adopted_period_days)
J['at_half_adopted'] = match(J.adopted_period_days / 2)
J['verdict'] = np.select(
    [J.at_adopted & J.at_alternative, J.at_adopted, J.at_alternative | J.at_2x_adopted, J.at_half_adopted],
    ['both?', 'adopted P', 'alternative / 2P', 'P/2'], 'other period')
cols = ['review_id', 'tic', 'gaia_dr3', 'physical_tier', 'open_period', 'adopted_period_days', 'period_alternative_days',
        'solution_type', 'period', 'period_error', 'eccentricity', 'eccentricity_error', 'semi_amplitude_primary',
        'semi_amplitude_primary_error', 'semi_amplitude_secondary', 'significance', 'verdict', 'period_resolution']
J[cols].sort_values(['open_period', 'verdict', 'review_id'], ascending=[False, True, True]).to_csv(out, index=False)
print(f"host rows with DR3 id {len(H)}, open-period rows {openp.sum()}; rows with a DR4 velocity orbit {J.review_id.nunique()}, "
      f"of them open {J[J.open_period].review_id.nunique()}")
print(pd.crosstab(J.verdict, J.open_period).to_string())
print(J[J.open_period & (J.verdict != 'other period')][['review_id', 'adopted_period_days', 'period_alternative_days', 'period',
      'period_error', 'eccentricity', 'semi_amplitude_primary', 'semi_amplitude_secondary', 'solution_type', 'verdict']].to_string(index=False))
