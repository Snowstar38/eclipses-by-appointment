"""Are depths measured on QLP light curves diluted by neighbours?
Run from the repository root:  python3 reviews/duet-findings/host-table/qlp_deblending.py
QLP turns difference-image flux into a light curve by adding each star's expected flux from its TIC
TESS magnitude (Huang et al. 2020, RNAAS 4, 204), which deblends the light curve on the assumption that
the variation is the target's. So a QLP depth should not need the 1 + contratio factor that the host
table's diluted depths need; it falls short only by the target's PSF light outside the aperture.
Test: review reports that give a QLP raw-fit depth beside background-subtracted TESScut 1x1/3x3/5x5
aperture depths (not deblended); compare QLP/1x1 and 1x1/5x5 with the TIC contamination ratio.
"""
import re, glob
import numpy as np, pandas as pd
tic = pd.read_csv('reviews/duet-findings/masses/tic-records.csv').set_index('ID')
trip = re.compile(r'1x1/3x3/5x5[^0-9]{0,60}?([\d.]+)/([\d.]+)/([\d.]+)')
qlp = re.compile(r'QLP[^0-9.]{0,45}?([\d]+\.[\d]+|[\d]+)')
rows = []
for f in sorted(glob.glob('reviews/**/REPORT.md', recursive=True)):
    t = open(f).read(); h = re.search(r'# TIC (\d+)', t)
    m = trip.search(t)
    if not (h and m):
        continue
    q = qlp.search(t[m.end():m.end() + 260])
    if not q:
        continue
    a1, a3, a5 = (float(x) for x in m.groups()); qd = float(q.group(1))
    if min(a1, a5, qd) <= 0:
        continue
    t_id = int(h.group(1))
    rows.append(dict(tic=t_id, a1=a1, a3=a3, a5=a5, qlp=qd, contratio=tic.contratio.get(t_id, np.nan),
                     Tmag=tic.Tmag.get(t_id, np.nan), report=f))
d = pd.DataFrame(rows).drop_duplicates('tic')
d['qlp_over_1x1'] = d.qlp / d.a1; d['qlp_over_3x3'] = d.qlp / d.a3; d['1x1_over_5x5'] = d.a1 / d.a5
k = d.dropna(subset=['contratio'])
k = k[(k.qlp_over_1x1 > 0.3) & (k.qlp_over_1x1 < 5)]   # drop mixed primary/secondary stacks and parse slips
print(f'reports with both depths: {len(d)}; with a TIC contamination ratio and a sane ratio: {len(k)}')
print('QLP apertures (radius 1.75 px and up) are about the size of the 3x3 box, so an undeblended QLP depth would match the 3x3 depth.')
print('contratio bin   n   QLP/3x3   QLP/1x1   1x1/5x5   1+contratio')
for lo, hi in [(0, 0.05), (0.05, 0.15), (0.15, 0.4), (0.4, 1.0), (1.0, 99)]:
    g = k[(k.contratio >= lo) & (k.contratio < hi)]
    if len(g):
        print(f'{lo:4.2f}-{hi:<5}  {len(g):3d}   {g.qlp_over_3x3.median():5.2f}     {g.qlp_over_1x1.median():5.2f}     '
              f'{g["1x1_over_5x5"].median():5.2f}     {1 + g.contratio.median():5.2f}')
s = k[['qlp_over_3x3', 'contratio']].rank().corr().iloc[0, 1]
print(f'Spearman rank correlation of QLP/3x3 with contratio: {s:.2f} (n = {len(k)})')
# A straight fit: log(QLP/3x3) = alpha * log(1 + contratio) + c. alpha = 0: QLP as diluted as a 3x3 box;
# alpha = 1: QLP carries the full 1 + contratio correction already.
x = np.log1p(k.contratio.values); y = np.log(k.qlp_over_3x3.values)
A = np.vstack([x, np.ones_like(x)]).T; (al, c0), *_ = np.linalg.lstsq(A, y, rcond=None)
r = y - A @ [al, c0]
se = np.sqrt((r ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())
print(f'log(QLP/3x3) = {al:.2f} (+- {se:.2f}) log(1+contratio) + {c0:.3f}')
print('\nR493: QLP 10.44 ppt (light curve), raw aperture 5.9 ppt, 13.1 +- 0.6 ppt on the target from the absolute '
      'difference-image flux (errata): QLP/true = 0.80, against 1/(1 + 0.736) = 0.58 if QLP were undeblended.')
k.sort_values('contratio').round(3).drop(columns='report').to_csv('reviews/duet-findings/host-table/qlp-deblending.csv', index=False)
