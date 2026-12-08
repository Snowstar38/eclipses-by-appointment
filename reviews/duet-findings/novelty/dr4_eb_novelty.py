"""The catalogue against Gaia DR4's eclipsing-binary table.

The catalogue's novelty screen (catalogue/systems-table.csv, prior_flag_detail) used Gaia DR3's vari_eclipsing_binary;
Gaia DR4 (2 December 2026) publishes a new eclipsing-binary table. This reads a house query of it for every catalogue row
and asks, per row: is the star in DR4's table, and does DR4's period agree with the catalogue's eclipse period (ratio
within 1% of 1, or of 2 or 1/2, the usual photometric aliases)?

Input: a CSV from the Gaia archive with, per catalogue row, dr3_source_id and the gaiadr4.vari_eclipsing_binary columns
(source_id, frequency, global_ranking, model_type, derived_primary_ecl_depth, frequency_rv_consistency_flag), joined
through gaiadr4.dr3_neighbourhood; rows with no DR4 eclipsing-binary entry may be absent or blank.
The ADQL that makes it (upload catalogue-dr3-ids.csv as a user table, here user_x.cat):
  SELECT c.row_id, c.gaia_dr3_source_id AS dr3_source_id, n.source_id AS dr4_source_id, n.angular_distance,
         e.frequency, e.global_ranking, e.model_type, e.derived_primary_ecl_depth, e.frequency_rv_consistency_flag
  FROM user_x.cat AS c
  JOIN gaiadr4.dr3_neighbourhood AS n ON n.dr3_source_id = c.gaia_dr3_source_id
  LEFT JOIN gaiadr4.vari_eclipsing_binary AS e ON e.source_id = n.source_id

Run from the repository root: python3 reviews/duet-findings/novelty/dr4_eb_novelty.py HOUSE_CSV
Needs pandas, numpy. Writes dr4-eb-novelty.csv and dr4-eb-novelty-output.txt beside this script."""
import sys, numpy as np, pandas as pd
HERE = 'reviews/duet-findings/novelty/'
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)


def main(path):
    cat = pd.read_csv('catalogue/systems-table.csv')
    h = pd.read_csv(path, dtype={'dr3_source_id': str, 'dr4_source_id': str})
    h = h.sort_values('global_ranking', ascending=False).drop_duplicates('dr3_source_id')
    cat['dr3_source_id'] = cat.gaia_dr3_source_id.astype('int64').astype(str)
    m = cat.merge(h[['dr3_source_id', 'dr4_source_id', 'frequency', 'global_ranking', 'model_type',
                     'derived_primary_ecl_depth', 'frequency_rv_consistency_flag']], on='dr3_source_id', how='left')
    m['in_dr4_eb'] = m.frequency.notna()
    m['P_dr4'] = 1/m.frequency
    r = m.eclipse_period_d/m.P_dr4
    m['agree'] = np.select([np.abs(r - 1) < 0.01, np.abs(r - 2) < 0.02, np.abs(r - 0.5) < 0.005], ['same', 'catalogue 2x DR4', 'catalogue DR4/2'],
                           default=np.where(m.in_dr4_eb, 'other', ''))
    m['prior_dr3'] = m.prior_flag_detail.fillna('').str.contains('Gaia DR3 vari_eclipsing_binary') & (m.prior_ml_flag == 'yes')
    m['chopard'] = m.in_chopard_vilhem.notna()
    m.to_csv(HERE + 'dr4-eb-novelty.csv', index=False, columns=['row_id', 'confidence', 'tic', 'dr3_source_id', 'dr4_source_id',
             'eclipse_period_d', 'P_dr4', 'agree', 'global_ranking', 'model_type', 'derived_primary_ecl_depth',
             'frequency_rv_consistency_flag', 'prior_ml_flag', 'chopard'], float_format='%.6f')
    P_(f'catalogue rows {len(m)}; resolved in the house query {m.dr3_source_id.isin(h.dr3_source_id).sum()}; '
       f'in DR4 vari_eclipsing_binary {m.in_dr4_eb.sum()}')
    for c, g in m.groupby('confidence'):
        P_(f'  {c}: {len(g)} rows, {g.in_dr4_eb.sum()} in DR4\'s table; agreement ' + ', '.join(f'{k} {v}' for k, v in g[g.in_dr4_eb].agree.value_counts().items()))
    nov = m[~m.chopard]
    P_(f'rows outside Chopard-Vilhem\'s lists: {len(nov)}; in DR4\'s table {nov.in_dr4_eb.sum()} '
       f'(same period {int((nov.agree == "same").sum())}, an alias {int(nov.agree.str.contains("2").sum())}, other {int((nov.agree == "other").sum())})')
    for k, g in m.groupby('prior_ml_flag'):
        P_(f'  prior_ml_flag {k}: {len(g)} rows, {g.in_dr4_eb.sum()} in DR4\'s table')
    oth = m[m.agree == 'other'].copy(); oth['ratio'] = oth.eclipse_period_d/oth.P_dr4
    P_(f'DR4 period agreeing with neither the catalogue nor an alias: {len(oth)}; their period ratios, quartiles '
       f'{" ".join(f"{q:.3f}" for q in oth.ratio.quantile([.25, .5, .75]))}')
    open(HERE + 'dr4-eb-novelty-output.txt', 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main(sys.argv[1])
