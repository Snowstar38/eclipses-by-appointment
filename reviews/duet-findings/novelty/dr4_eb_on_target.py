"""Does Gaia DR4's own photometry see the catalogue's eclipses on the target? Gaia measures each source in a window of
about 0.7" x 2.1", so an eclipse in DR4's vari_eclipsing_binary row for the target's own Gaia source, at the catalogue's
eclipse period (or a 2x, 1/2x, 3x, 1/3x alias, 1% tolerance), is an independent survey detection that puts the
eclipse on the target or on a source within about 2" of it, where TESS's 21" pixels cannot.

Inputs: the house's join of the 2,050 catalogue rows to DR4 (reviews/2026-12-08-errata-run98-asks/dr4-eb-novelty.csv,
DR3-to-DR4 match within 1"), catalogue/systems-table.csv, the reviews' host-stars.csv tables for each probable row's
limitation, and ztf/ztf-eclipse-check-probable.csv for the overlap with ZTF.
1. Per probable row with a DR4 row at the eclipse period: DR4's primary depth (mag -> ppt) against the tabled TESS depth.
2. The same depth ratio for the confirmed rows (control).
3. Rate test: the share of rows in DR4's table at the eclipse period, by G (<=11, 11-12, 12-13, 13-14, >14) and
   period (<=2, 2-5, 5-10, 10-20, >20 d) for confirmed rows, applied to the probable rows in the same cells.
Needs numpy, pandas. Run from the repository root; writes novelty/dr4-eb-on-target.csv and prints to
novelty/dr4-eb-on-target-output.txt."""
import glob, numpy as np, pandas as pd
D = 'reviews/duet-findings/'
j = pd.read_csv('reviews/2026-12-08-errata-run98-asks/dr4-eb-novelty.csv')
s = pd.read_csv('catalogue/systems-table.csv').set_index('row_id')
s['dep'] = pd.to_numeric(s.primary_depth_ppt.astype(str).str.replace('~', '').str.split('–').str[0], errors='coerce')
f = pd.to_numeric(j.frequency, errors='coerce'); pe = pd.to_numeric(j.eclipse_period_d, errors='coerce')
j['mult'] = np.nan
for m in (1, 2, 0.5, 3, 1 / 3):
    x = (np.abs(1 / f - m * pe) / (m * pe) < 0.01) & j.mult.isna()
    j.loc[x, 'mult'] = m
a = j[j.mult.notna() & (j.angular_distance < 1)].set_index('row_id')
a['tier'] = s.confidence.reindex(a.index); a['tess_ppt'] = s.dep.reindex(a.index)
a['gaia_ppt'] = 1e3 * (1 - 10 ** (-0.4 * a.derived_primary_ecl_depth.astype(float))); a['ratio'] = a.gaia_ppt / a.tess_ppt
H = pd.concat([pd.read_csv(p) for p in sorted(glob.glob('reviews/**/host-stars.csv', recursive=True))
               if 'review_id' in pd.read_csv(p, nrows=0).columns]).drop_duplicates('review_id', keep='last').set_index('review_id')
z = pd.read_csv(D + 'ztf/ztf-eclipse-check-probable.csv').set_index('row_id')
zt = (z.verdict == 'eclipse on target') & (z.ztf_depth_ppt / z.tess_depth_ppt >= 0.4)
a['ztf_on_target'] = [bool(zt.get(r, False)) for r in a.index]
a['limitation'] = [str(H.limitation.get(r, '')) if 'limitation' in H else '' for r in a.index]
a['method'] = s.method_category.reindex(a.index)
pr = a[a.tier == 'probable']
pr[['tic', 'mult', 'tess_ppt', 'gaia_ppt', 'ratio', 'ztf_on_target', 'method', 'limitation']].sort_index().to_csv(D + 'novelty/dr4-eb-on-target.csv', float_format='%.4g')
print(f'DR4 EB row at the eclipse period or an alias, on the target\'s Gaia source (match < 1"): {len(a)} rows, '
      f'{(a.tier == "confirmed").sum()} confirmed, {len(pr)} probable')
for t, g in a.groupby('tier'):
    r = g.ratio.dropna(); q = np.percentile(r, [16, 50, 84])
    print(f'   {t}: DR4 / TESS primary depth median {q[1]:.2f} (16-84%: {q[0]:.2f}-{q[2]:.2f}; {len(r)} with a tabled depth; min {r.min():.2f})')
print(f'probable: {pr.ztf_on_target.sum()} also on target in ZTF, {(~pr.ztf_on_target).sum()} not; multiples {pr.mult.value_counts().to_dict()}')
lim = pr.limitation.str.lower()
print(f'   limitations (host tables): source attribution {lim.str.contains("attribution").sum()}, '
      f'one TESS reduction / no ground survey {lim.str.contains("second look").sum()}, '
      f'factor-of-two period alternative {lim.str.contains("factor-of-two").sum()}, no host-table row {(pr.limitation.isin(["", "nan"])).sum()}')
print('   ' + ', '.join(pr.sort_index().index))
t = s[s.eclipse_period_d.notna() & s.gaia_g_mag.notna()].copy(); t['agree'] = t.index.isin(a.index)
t['Gb'] = pd.cut(t.gaia_g_mag, [0, 11, 12, 13, 14, 30]); t['Pb'] = pd.cut(t.eclipse_period_d, [0, 2, 5, 10, 20, 1e5])
c = t[t.confidence == 'confirmed'].groupby(['Gb', 'Pb'], observed=True).agree.mean()
p = t[t.confidence == 'probable'].groupby(['Gb', 'Pb'], observed=True).agree.agg(['sum', 'size'])
p['rate'] = c.reindex(p.index).fillna(0); e = (p['size'] * p.rate).sum(); sd = np.sqrt((p['size'] * p.rate * (1 - p.rate)).sum())
print(f'rate test (rows with G and a period): confirmed {t[t.confidence == "confirmed"].agree.sum()} of {(t.confidence == "confirmed").sum()}; '
      f'probable {int(p["sum"].sum())} of {int(p["size"].sum())} against {e:.1f} +- {sd:.1f} at the confirmed rate in the same G and period cells')
