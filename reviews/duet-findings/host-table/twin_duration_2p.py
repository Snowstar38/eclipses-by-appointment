"""Equal-dip rows: can the eclipse duration belong to circular twins at 2P?
Run from the repository root:  python3 reviews/duet-findings/host-table/twin_duration_2p.py
Writes twin-duration-2p.csv next to this script; print goes to twin-duration-2p-output.txt.

At 2P, equal dips at phase 0.5 with equal depths force e cos w = 0 and equal impact parameters
(twin depths depend on impact), so e sin w = 0: a circular orbit of two equal stars. Model: two equal
limb-darkened disks of equal brightness. The fitted depth (Earthshine) gives the most grazing impact
allowed (third light would make it less grazing and the eclipse longer). Each star's radius is the
smaller of the TIC combined-light radius / sqrt(2) and the main-sequence radius at the TIC Teff
(a short model eclipse, so the test is conservative); total mass 2 x TIC mass. ratio = fitted T14 /
model T14. Calibration with the same model: rows whose period a measured secondary already fixes.
"""
import os
import numpy as np
import pandas as pd

G, Msun, Rsun = 6.674e-11, 1.989e30, 6.957e8
D = 'reviews/duet-findings/host-table/'
HERE = os.path.dirname(os.path.abspath(__file__))
E = pd.read_csv(D + 'earthshine-pop-results-855.csv').drop_duplicates('review_id').set_index('review_id')
t = pd.read_csv(D + 'equal-dips-2P-test.csv').set_index('review_id')
u1, u2 = 0.5, 0.2
n = 601
x = np.linspace(-1, 1, n)
X, Y = np.meshgrid(x, x)
r2 = X**2 + Y**2
mu = np.sqrt(np.clip(1 - r2, 0, 1))
I = (1 - u1 * (1 - mu) - u2 * (1 - mu)**2) * (r2 <= 1)
I /= I.sum()
ss = np.linspace(0, 2, 201)
ff = np.array([I[((X - s)**2 + Y**2) <= 1].sum() for s in ss])
MS = np.array([(0.39, 3410), (0.45, 3560), (0.50, 3680), (0.58, 3850), (0.63, 4050), (0.70, 4440), (0.76, 4830),
               (0.86, 5270), (0.90, 5490), (0.92, 5660), (1.00, 5770), (1.10, 5920), (1.18, 6100), (1.40, 6510),
               (1.50, 6810), (1.70, 7220), (1.80, 8180), (2.20, 9700), (3.0, 12000)])   # Pecaut & Mamajek, rounded


def ratio(df, period_factor):
    s = np.interp(-2 * df.depth_fit_ppt / 1e3, -ff, ss)
    R = np.minimum(df.rad / np.sqrt(2), np.interp(df.teff, MS[:, 1], MS[:, 0]))
    v = (2 * np.pi * G * 2 * df.mass * Msun / (period_factor * df.P_d * 86400))**(1 / 3)
    model = 2 * R * Rsun * np.sqrt(4 - s**2) / v / 3600
    return s, model, df.T14_fit_h / model


def show(lab, r):
    q = r.quantile([0, .5, 1]).round(2).tolist()
    print(f"  {lab}: n = {len(r)}, min {q[0]}, median {q[1]}, max {q[2]}")


print("Calibration (same model, rows whose period a measured secondary fixes)")
c = E[(E.period_check == 'P: secondary at 0.5') & (E.sec_depth_ppt / E.depth_fit_ppt > 0.8) & (E.depth_fit_ppt < 500)
      & (E.logg > 3.5) & E.T14_fit_h.notna()]
c = c[(c.sec_T14_h / c.T14_fit_h).between(0.8, 1.25)]
show("circular near-twins at P (equal secondary at phase 0.5, equal durations)", ratio(c, 1)[2])
show("  of these, P > 8 d", ratio(c[c.P_d > 8], 1)[2])
two = t[t.verdict == '2P'].index
show("equal-dip rows Earthshine's parity test puts at 2P (unequal alternate eclipses), at 2P", ratio(E.loc[two], 2)[2])

q = E.loc[t.index]
q = q[(q.depth_fit_ppt < 500) & q.T14_fit_h.notna()]
s, model, r = ratio(q, 2)
o = pd.DataFrame(dict(P_d=q.P_d, teff=q.teff, rad=q.rad, mass=q.mass, depth_ppt=q.depth_fit_ppt, T14_h=q.T14_fit_h,
                      impact=s.round(2), T14_twin_2P_h=model.round(2), ratio=r.round(2),
                      P_excluded_strict=t.P_excluded_strict.reindex(q.index), P_excluded_default=t.P_excluded_default.reindex(q.index),
                      parity=t.verdict.reindex(q.index)))
A = 1 / (2**(1 / 3) * o.ratio)                       # needed speed factor at P for twins
o['e_min_at_P'] = ((A**2 - 1) / (A**2 + 1)).clip(lower=0).round(2)   # periastron at the eclipse (w = 90 deg)
o['reading'] = np.where(o.ratio <= 0.6, '2P excluded: eccentric at P',
                        np.where(o.ratio < 0.7, '2P disfavoured', 'consistent with 2P'))
o.to_csv(os.path.join(HERE, 'twin-duration-2p.csv'))
print(f"\nEqual-dip rows with a fitted depth below 500 ppt and a T14: {len(o)} of {len(t)}")
print(o.reading.value_counts().to_string())
print("\nby the invisible-secondary test (P excluded strict / default only / not excluded):")
grp = np.where(o.P_excluded_strict.astype(str) == 'True', 'strict',
               np.where(o.P_excluded_default.astype(str) == 'True', 'default only', 'not excluded'))
print(pd.crosstab(o.reading, grp).to_string())
cols = ['P_d', 'teff', 'rad', 'depth_ppt', 'T14_h', 'T14_twin_2P_h', 'ratio', 'e_min_at_P', 'P_excluded_strict', 'P_excluded_default']
print("\n2P excluded (ratio <= 0.6):")
print(o[o.ratio <= 0.6].sort_values('ratio')[cols].to_string())
print("\n2P disfavoured (0.6 < ratio < 0.7, well below every calibration row):")
print(o[(o.ratio > 0.6) & (o.ratio < 0.7)].sort_values('ratio')[cols].to_string())

print("\nby period (eccentric orbits are rare below about 10 d; Tidal circularisation):")
print(pd.crosstab(pd.cut(o.P_d, [0, 5, 10, 15, 25, 60]), o.reading).to_string())
from math import comb
N, K, n = len(o), int((o.ratio <= 0.6).sum()), int((o.P_d < 10).sum())
k = int(((o.ratio <= 0.6) & (o.P_d < 10)).sum())
if k == 0:
    print(f"none of the {n} rows below 10 d has ratio <= 0.6; chance of that with {K} of {N} placed at random: {comb(N - K, n) / comb(N, n):.1e}")
