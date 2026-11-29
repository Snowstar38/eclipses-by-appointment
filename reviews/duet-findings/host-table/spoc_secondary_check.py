"""Tabled secondary depths against SPOC's own detections of the same secondary.
Run from the repository root:
  python3 reviews/duet-findings/host-table/spoc_secondary_check.py
For host-table rows that are also in Fable's SPOC candidate list at the same period, with the
secondary at the same phase (within 0.02), the SPOC data-validation weak-secondary depth and
the depths of the second TCEs found at that period and phase are parsed from the candidate
notes. Each is compared with the table's secondary depth, after scaling by the two
primaries' depth ratio (the table and SPOC differ in dilution). Rows that disagree by more
than 2x against every SPOC measurement are listed, and for them the circular-orbit bound of
invisible_secondary.py is rerun with the SPOC depth.
"""
import re, sys
import numpy as np, pandas as pd
D = 'reviews/duet-findings/'
sys.path.insert(0, D + 'host-table')
h = pd.read_csv('reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv')
c = pd.read_csv('reviews/2026-11-24-fable-paired-review/fable-inputs/candidates.csv')
m = h.merge(c, on='tic', suffixes=('_h', '_c'))
m = m[m.secondary_depth_ppt_h.notna()]
m = m[abs(m.adopted_period_days / m.period_d - 1) < 1e-3]
out = []
for _, r in m.iterrows():
    n = str(r.notes)
    if 'P doubled' in n:
        continue
    dv = re.search(r'DV weak-secondary ([\d.]+) ppt at (\d+) sigma', n)
    tce = re.search(r'second TCE at same period, phase:depth_ppm ([\d.:|]+)', n)
    meas = []
    if dv:
        meas.append(('DV', 0.5, float(dv.group(1)), int(dv.group(2))))
    if tce:
        for pd_ in tce.group(1).split('|'):
            ph, dp = pd_.split(':')
            meas.append(('TCE', float(ph), float(dp) / 1000, None))
    sph = r.secondary_phase_h
    near = [x for x in meas if x[0] == 'DV' or abs(((x[1] - sph + 0.5) % 1) - 0.5) < 0.02]
    if not near or abs(((sph - 0.5 + 0.5) % 1) - 0.5) > 0.03 and not any(x[0] == 'TCE' for x in near):
        continue
    scale = r.depth_ppt_h / r.depth_ppt_c          # table primary / SPOC primary
    rel = [r.secondary_depth_ppt_h / (x[2] * scale) for x in near]
    out.append(dict(review_id=r.review_id, tier=r.physical_tier, P_d=r.adopted_period_days,
                    prim_table=r.depth_ppt_h, prim_spoc=round(r.depth_ppt_c, 2), sec_table=r.secondary_depth_ppt_h,
                    sec_phase_table=sph, spoc_dv=dv.group(1) if dv else '', spoc_dv_sigma=dv.group(2) if dv else '',
                    spoc_tce=';'.join(f'{x[1]}:{x[2]:.2f}' for x in near if x[0] == 'TCE'),
                    table_over_spoc_min=round(min(rel), 3), table_over_spoc_max=round(max(rel), 3)))
o = pd.DataFrame(out)
o.to_csv(D + 'host-table/spoc-secondary-check.csv', index=False)
rel = np.concatenate([[x.table_over_spoc_min, x.table_over_spoc_max] for x in o.itertuples()])
print(f'{len(o)} rows with a tabled secondary that SPOC also measured at the same period and phase')
mid = np.sqrt(o.table_over_spoc_min * o.table_over_spoc_max)
print(f'table / SPOC secondary depth, scaled by the primaries: median {np.median(mid):.2f}, '
      f'16-84% {np.percentile(mid, 16):.2f}-{np.percentile(mid, 84):.2f}')
bad = o[(o.table_over_spoc_max < 0.5) | (o.table_over_spoc_min > 2)]
print('disagree by more than 2x with every SPOC measurement:')
print(bad.to_string(index=False))
import invisible_secondary as iv
e = pd.read_csv(D + 'host-table/earthshine-pop-results-855.csv').set_index('review_id')
print('\ncircular-orbit secondary a main-sequence companion makes (invisible_secondary bound), against SPOC:')
for rid in bad.review_id:
    if rid not in e.index:
        print(rid, 'no Earthshine fit'); continue
    r = e.loc[rid].copy()
    _, pf, _ = iv.bound(r)
    b = bad[bad.review_id == rid].iloc[0]
    sp = [float(b.spoc_dv)] if b.spoc_dv != '' else []
    sp += [float(x.split(':')[1]) for x in b.spoc_tce.split(';') if x]
    print(f'{rid}: predicted {pf:.1f} ppt at the fitted primary {r.depth_fit_ppt:.1f} ppt; SPOC {min(sp):.1f}-{max(sp):.1f} ppt '
          f'(SPOC primary {b.prim_spoc}); table {b.sec_table} ppt')

# the rows tabled deeper than SPOC are the close binaries, where an ellipsoidal minimum sits at phase 0.5
from scipy.stats import mannwhitneyu, spearmanr
o = o.join(e[['rad', 'mass']], on='review_id')
o['ra3'] = (o.rad / ((o.mass * (o.P_d / 365.25) ** 2) ** (1 / 3) * 215.032)) ** 3
o['mid'] = np.sqrt(o.table_over_spoc_min * o.table_over_spoc_max)
k = o.dropna(subset=['ra3'])
deep = k.mid > 2
print(f'\n(R1/a)^3 from the TIC radius and mass: rows tabled > 2x deeper than SPOC {np.median(k[deep].ra3):.4f} '
      f'(n {deep.sum()}), the rest {np.median(k[~deep].ra3):.4f} (n {(~deep).sum()}); Mann-Whitney p {mannwhitneyu(k[deep].ra3, k[~deep].ra3).pvalue:.1g}')
print(f'spearman of table/SPOC against (R1/a)^3: {spearmanr(k.ra3, k.mid).statistic:.2f} (p {spearmanr(k.ra3, k.mid).pvalue:.1g}); '
      f'of the {int((k.ra3 > 0.01).sum())} rows with (R1/a)^3 > 0.01, {int((k[k.ra3 > 0.01].mid > 2).sum())} are tabled > 2x deeper, of the rest {int((k[k.ra3 <= 0.01].mid > 2).sum())}')
