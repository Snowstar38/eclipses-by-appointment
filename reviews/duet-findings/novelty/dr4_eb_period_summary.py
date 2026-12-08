"""Summary of the TESS test of every catalogue row whose Gaia DR4 eclipsing-binary period matches no alias of the
eclipse period (novelty/dr4_eb_period_check.py output), and of what drives DR4's period disagreements.

1. Per row: box significance z and depth at the eclipse period and at DR4's period.
2. Sampling aliases: does f_DR4 sit at m*f_ecl + k*f_a (m = 1, 2, 1/2; k = +-1, +-2) for Gaia's 62.97-d precession,
   its 6-h spin or a year, more often than for the same periods shuffled across rows?
3. Agreement rate of all 381 DR4 rows with the eclipse period, by eclipse period.
Needs numpy, pandas. Run from the repository root; prints to novelty/dr4-eb-period-summary-output.txt."""
import re, numpy as np, pandas as pd
CHK = 'reviews/duet-findings/novelty/dr4-eb-period-check-output.txt'
JOIN = 'reviews/2026-12-08-errata-run98-asks/dr4-eb-novelty.csv'

rows, cur = [], None
for l in open(CHK):
    m = re.match(r'(\S+) TIC (\d+): (.*)', l)
    if m:
        cur = dict(row=m.group(1), tic=int(m.group(2)), lc=('no TESS' not in l)); rows.append(cur); continue
    m = re.match(r'\s+(eclipse|DR4 EB)\s+P\s+([\d.]+) d: best P\s+([\d.]+), z\s+([-\d.]+), p_trial ([\d.]+), depth\s+([-\d.]+) ppt .*?; (\d+) of (\d+) covered', l)
    if m and cur is not None:
        k = 'e' if m.group(1) == 'eclipse' else 'd'
        cur.update({f'P_{k}': float(m.group(2)), f'z_{k}': float(m.group(4)), f'dep_{k}': float(m.group(6)), f'ns_{k}': int(m.group(7)), f'nc_{k}': int(m.group(8))})
d = pd.DataFrame(rows); n0 = len(d); d = d[d.lc].reset_index(drop=True)
print(f'{n0} rows; {len(d)} with a TESS light curve on the bucket')
print(f'z at the eclipse period above z at DR4\'s: {(d.z_e > d.z_d).sum()} of {len(d)}; median z_DR4 / z_ecl {np.median(d.z_d / d.z_e):.2f}')
print(f'every covered event at least half the deepest: eclipse period {(d.ns_e == d.nc_e).sum()}, DR4 period {((d.ns_d == d.nc_d) & (d.nc_d >= 2)).sum()} '
      f'(with two or more covered events)')
print('rows where DR4\'s period scores higher:')
for r in d[d.z_d > d.z_e].itertuples():
    print(f'   {r.row}: P_ecl {r.P_e} d (z {r.z_e:.0f}, {r.ns_e}/{r.nc_e} events, {r.dep_e:.0f} ppt), P_DR4 {r.P_d} d (z {r.z_d:.0f}, {r.ns_d}/{r.nc_d}, {r.dep_d:.0f} ppt)')

fe, fd = 1 / d.P_e.values, 1 / d.P_d.values
FA = {'precession 62.97 d': 1 / 62.97, 'spin 6 h': 4.0, 'year': 1 / 365.25}
def alias(fe, fd, tol):
    hit = np.zeros(len(fe), bool); lab = [''] * len(fe)
    for name, fa in FA.items():
        for m in (1, 2, 0.5):
            for k in (-2, -1, 1, 2):
                x = np.abs(fd - (m * fe + k * fa)) < tol * fd
                for i in np.where(x & ~hit)[0]:
                    lab[i] = f'{m:g} f_ecl {k:+d} f({name})'
                hit |= x
    return hit, lab
print('\nGaia sampling aliases (f_DR4 = m f_ecl + k f_a):')
for tol in (0.002, 0.005):
    hit, lab = alias(fe, fd, tol)
    rng = np.random.default_rng(1); ctrl = [alias(fe, rng.permutation(fd), tol)[0].sum() for _ in range(500)]
    print(f'   tolerance {tol:.3f}: {hit.sum()} of {len(d)}, against {np.mean(ctrl):.1f} +- {np.std(ctrl):.1f} with DR4 periods shuffled across rows')
    if tol == 0.002:
        print('      ' + '; '.join(f'{d.row[i]} {lab[i]}' for i in np.where(hit)[0]))

j = pd.read_csv(JOIN, dtype={'tic': str}); j = j[pd.to_numeric(j.frequency, errors='coerce') > 0].drop_duplicates('row_id')
pe, p4 = j.eclipse_period_d.astype(float), 1 / j.frequency.astype(float)
agree = np.zeros(len(j), bool)
for m in (1, 2, 0.5, 3, 1 / 3):
    agree |= np.abs(p4 - m * pe) / (m * pe) < 0.01
print(f'\nAll {len(j)} DR4 rows: {agree.sum()} at the eclipse period or a 2x, 1/2x, 3x, 1/3x alias. By eclipse period:')
g = pd.DataFrame(dict(agree=agree, pe=pe)).groupby(pd.cut(pe, [0, 2, 5, 10, 20, 1e4]), observed=True).agree
for (iv, a), (_, n) in zip(g.mean().items(), g.size().items()):
    print(f'   P {iv}: {n:4d} rows, {100 * a:3.0f}% agree')
gr = pd.to_numeric(j.global_ranking, errors='coerce')
g = pd.DataFrame(dict(agree=agree, gr=gr)).groupby(pd.qcut(gr, 4), observed=True).agree.mean()
print('   by DR4 global_ranking quartile: ' + ', '.join(f'{100 * a:.0f}%' for a in g.values))

s = pd.read_csv('catalogue/systems-table.csv').set_index('row_id')
jj = j.set_index('row_id'); jj['agree'] = np.asarray(agree, bool)
tier = s.confidence
cls = pd.Series('no DR4 EB row with a period', index=s.index)
cls[cls.index.isin(jj.index[~jj.agree])] = 'DR4 EB at another period'
cls[cls.index.isin(jj.index[jj.agree])] = 'DR4 EB at the eclipse period or an alias'
print(f'\nThe {len(s)} catalogue rows (catalogue/systems-table.csv) by tier:')
print(pd.crosstab(cls, tier, margins=True).to_string())
