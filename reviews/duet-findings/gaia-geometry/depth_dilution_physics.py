"""Do the R systems' tabled (QLP) depths need a dilution correction?  A physical test with Gaia's companions.
Run from the repository root:  python3 reviews/duet-findings/gaia-geometry/depth_dilution_physics.py
For kind-0 Gaia SB1 systems in gaia-geometry/companion-size.csv (companion in front, house m1, TIC r1,
mass function), the companion's mass at i = 90 deg gives its M-dwarf radius (R = M in solar units,
no inflation), and so the eclipse depth it makes: 1.15 (R2/R1)^2 (limb darkening near b ~ 0.5).
Kept: 0.1 < m2 < 0.7 Msun and m2 < 0.6 m1 (companion light negligible in TESS).
If the tabled depths are diluted by neighbours, observed/predicted radius falls as (1 + contratio)^-0.5;
if they are deblended (QLP), it stays flat.  Grazing eclipses scatter low in every bin alike.
"""
import numpy as np, pandas as pd
D = 'reviews/duet-findings/'
c = pd.read_csv(D + 'gaia-geometry/companion-size.csv')
tic = pd.read_csv(D + 'masses/tic-records.csv').set_index('ID')
c['contratio'] = c.tic.map(tic.contratio)


def m2_from_f(f, m1):
    lo, hi = 0.0, 20.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if mid ** 3 / (m1 + mid) ** 2 < f else (lo, mid)
    return 0.5 * (lo + hi)


c['m2h'] = [m2_from_f(f, m) for f, m in zip(c.fm, c.m1)]
k = c[(c.m2h > 0.1) & (c.m2h < 0.7) & (c.m2h < 0.6 * c.m1) & c.contratio.notna() & (c.depth_ppt > 0) & (c.r1 < 2.5)].copy()
k['r2_pred'] = k.m2h   # M dwarfs: R ~ M (Rsun, Msun) for 0.1-0.7 Msun
k['r2_obs'] = k.r1 * np.sqrt(k.depth_ppt / 1e3 / 1.15)
k['ratio'] = k.r2_obs / k.r2_pred
print(f'kind-0 SB1 systems with an M-dwarf companion, TIC r1 < 2.5 Rsun and a contamination ratio: {len(k)}')
print('contratio bin    n   median R2_obs/R2_pred (16-84%)    expected if diluted')
base = None
for lo, hi in [(0, 0.03), (0.03, 0.1), (0.1, 0.3), (0.3, 1.0), (1.0, 99)]:
    g = k[(k.contratio >= lo) & (k.contratio < hi)]
    if len(g) < 3:
        continue
    med = g.ratio.median(); base = base or med
    print(f'{lo:4.2f}-{hi:<5}   {len(g):3d}   {med:5.2f} ({g.ratio.quantile(.16):.2f}-{g.ratio.quantile(.84):.2f})'
          f'               {base / np.sqrt(1 + g.contratio.median()) * np.sqrt(1 + k[k.contratio < 0.03].contratio.median()):5.2f}')
x = np.log1p(k.contratio.values); y = np.log(k.ratio.values)
A = np.vstack([x, np.ones_like(x)]).T; (al, c0), *_ = np.linalg.lstsq(A, y, rcond=None)
r = y - A @ [al, c0]; se = np.sqrt((r ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())
med_abs = np.median(np.abs(r - np.median(r)))
# robust slope: repeat on rows within 3 MAD
keep = np.abs(r - np.median(r)) < 3 * 1.4826 * med_abs
(al2, c2), *_ = np.linalg.lstsq(A[keep], y[keep], rcond=None)
r2 = y[keep] - A[keep] @ [al2, c2]; se2 = np.sqrt((r2 ** 2).sum() / (keep.sum() - 2) / ((x[keep] - x[keep].mean()) ** 2).sum())
print(f'log(R2_obs/R2_pred) = {al:+.2f} (+- {se:.2f}) log(1 + contratio): 0 if deblended, -0.5 if diluted')
print(f'  without 3-MAD outliers ({(~keep).sum()} dropped): {al2:+.2f} (+- {se2:.2f})')
print(f'all: median R2_obs/R2_pred {k.ratio.median():.2f}')
k[['review_id', 'tic', 'tier', 'P', 'e', 'm1', 'r1', 'm2h', 'depth_ppt', 'contratio', 'r2_pred', 'r2_obs', 'ratio']].round(4) \
    .to_csv(D + 'gaia-geometry/depth-dilution-physics.csv', index=False)
