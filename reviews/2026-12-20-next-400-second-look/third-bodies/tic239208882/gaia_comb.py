"""TIC 239208882: what Gaia DR4 G epoch photometry (85 visits, BTJD -41..1834 = 2014.9-2020.0) allows for the primary
eclipse's linear ephemeris before TESS. The 75 ppt, 4.4 h primary is 40 times the visit scatter (1.5 ppt), so any visit
inside an eclipse would show it. Scan of the mean period P for primaries at T = 2555.79485 + n P (n < 0): model = trapezoid
(T14 4.4 h, 0.45 of the half-width in ingress, 73 ppt), chi2 with 2 ppt per visit, each visit capped at 25. A real orbit
wanders from any line by the observed +-1.4 h, so the allowed bands are blurred by that much: use it as a comb, not a fit.
Visits with a deficit over 5 ppt: BTJD 575.263 (5.6), 1233.038 (16.4; the visits 1.8 h before and 4.2 h after are flat),
1615.077 (6.5). Run from the repository root:
  python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic239208882/gaia_comb.py > .../gaia-comb-output.txt"""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nbody as N
tg, yg = N.gaia_visits(); T0 = 2555.79485
c0 = np.minimum((yg/2)**2, 25).sum()
print(f'{len(tg)} visits; chi2 with no eclipse at any visit {c0:.1f}; deficits > 4 ppt: ' + ', '.join(f'{t:.4f} ({y:.1f} ppt)' for t, y in zip(tg, yg) if y > 4))
Ps = np.arange(17.0850, 17.1250, 0.00002); chi = []
for P in Ps:
    dt = ((tg - T0 + P/2) % P - P/2)*24
    chi.append(np.minimum(((yg - N.shape(dt, 4.4, 73.0, 0.45))/2)**2, 25).sum())
chi = np.array(chi); ok = chi < c0 + 9
print(f'best chi2 {chi.min():.1f} at P = {Ps[np.argmin(chi)]:.5f} d')
edges = np.flatnonzero(np.diff(np.r_[0, ok.astype(int), 0])); bands = [(Ps[a], Ps[b - 1]) for a, b in zip(edges[::2], edges[1::2])]
print('mean periods 2014.9-2021.9 with no visit caught deep in a primary (chi2 < null + 9):')
for a, b in bands:
    w = (Ps >= a) & (Ps <= b); j = np.argmin(chi[w]); P = Ps[w][j]
    dt = ((tg - T0 + P/2) % P - P/2)*24; hit = [(round(float(t), 3), round(float(d), 2), round(float(y), 1)) for t, d, y in zip(tg, dt, yg) if abs(d) < 2.6]
    print(f'  {a:.5f}-{b:.5f} d (width {1e3*(b-a):.2f} mdays), min chi2 {chi[w].min():.1f}; visits within 2.6 h of a primary at the best P (btjd, hours from centre, deficit ppt): {hit}')
print(f'fraction of 17.085-17.125 d allowed: {ok.mean():.2f}; of Gaia\'s 17.1063 +- 0.0053 d: {ok[(Ps > 17.1010) & (Ps < 17.1116)].mean():.2f}')
for P in (17.09360, 17.10410, 17.10566, 17.1063):
    dt = ((tg - T0 + P/2) % P - P/2)*24; j = np.argsort(np.abs(dt))[:5]
    print(f'P = {P}: chi2 {np.minimum(((yg - N.shape(dt, 4.4, 73.0, 0.45))/2)**2, 25).sum():.1f}; nearest visits (btjd, h from centre, deficit): ' + ', '.join(f'{tg[i]:.3f} {dt[i]:+.2f} {yg[i]:.1f}' for i in j))
# the 16 ppt visit as a primary ingress: which period would that need
for n in (77, 78):
    print(f'if BTJD 1233.038 were {n} cycles before the first TESS primary (mid-eclipse 1233.12 for an ingress point): P = {(T0 - 1233.12)/n:.4f} d')
