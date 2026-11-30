"""Do QLP's 2025-26 products tilt eclipse times inside a sector? A population test for R1003's sector-101 drift.

For every target in timing/etv-events.csv (times corrected with time_offsets.correction_min), the local period in
each sector with 4 or more events (a line per sector, its error scaled by the scatter about the line when above 1)
minus the target's period over all sectors, in seconds per day. Per sector from 85: a fit of those drifts as
a + k * (the in-sector rate of the Roemer delay); a product that left part of the barycentric correction out of a
sector gives k near -1 (or +1, by sign), one with a clock drift gives a common a. Then the weighted mean drift in
s98-104, and what that sector's fit predicts for R1003 in s101 against R1003's own drift
(triples/r1003-scatter-errors-output.txt).
usage (from the repository root): python3 reviews/duet-findings/timing/insector_drift.py
"""
import math
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd
from time_offsets import roemer_min, correction_min, positions  # noqa: E402

pos, rid = positions()
e = pd.read_csv('reviews/duet-findings/timing/etv-events.csv'); e['tic'] = e.tic.astype(str); e = e[e.tic.isin(pos)]
rows = []
for tic, g in e.groupby('tic'):
    ra, dec = pos[tic]
    g = g.assign(tc=g.t_mid.values - correction_min(g.sector.values, g.t_mid.values, ra, dec, tic=tic) / 1440)
    w = 1 / g.err_d ** 2; A = np.vstack([np.ones(len(g)), g.cycle]).T
    P = np.linalg.solve(A.T @ (A * w.values[:, None]), A.T @ (w * g.tc))[1]
    for s, gg in g.groupby('sector'):
        if len(gg) < 4:
            continue
        E = gg.cycle.values.astype(float); y = gg.tc.values * 86400; ww = 1 / (gg.err_d.values * 86400) ** 2
        B = np.column_stack([np.ones_like(E), E - E.mean()]); C = np.linalg.inv(B.T @ (B * ww[:, None])); c = C @ B.T @ (ww * y)
        f = max(1.0, math.sqrt(((y - B @ c) ** 2 * ww).sum() / (len(E) - 2)))
        rr = np.polyfit(gg.tc.values, roemer_min(gg.tc.values, ra, dec) * 60, 1)[0]     # Roemer rate, s per day
        rows.append(dict(rid=rid.get(tic, tic), sector=int(s), n=len(E), drift=(c[1] - P * 86400) / P,
                         err=math.sqrt(C[1, 1]) * f / P, roemer_rate=rr))
q = pd.DataFrame(rows)
print('in-sector drift (s per day) = a + k * Roemer rate (s per day), per sector with 3 or more targets')
fits = {}
for s in sorted(q.sector.unique()):
    z = q[q.sector == s]
    if s < 85 or len(z) < 3:
        continue
    w = 1 / z.err ** 2; A = np.vstack([np.ones(len(z)), z.roemer_rate]).T
    C = np.linalg.inv(A.T @ (A * w.values[:, None])); c = C @ A.T @ (w * z.drift); chi = (((z.drift - A @ c) ** 2) * w).sum()
    fits[s] = (c, C)
    print(f'  s{s}: {len(z):2d} targets, a {c[0]:+6.2f} +- {math.sqrt(C[0, 0]):4.2f}, k {c[1]:+5.2f} +- {math.sqrt(C[1, 1]):4.2f}, '
          f'chi2 {chi:5.1f} for {len(z) - 2}; Roemer rates {z.roemer_rate.min():+.1f} to {z.roemer_rate.max():+.1f}')
print('weighted mean drift per sector (s per day):')
for s in range(98, 105):
    z = q[q.sector == s]
    if len(z) == 0:
        continue
    w = 1 / z.err ** 2; mu = (z.drift * w).sum() / w.sum()
    print(f'  s{s}: {len(z):2d} targets, {mu:+.2f} +- {w.sum() ** -0.5:.2f}; ' + ' '.join(f'{r.rid} {r.drift:+.1f}' for r in z.itertuples()))
ra, dec = 193.786609, -65.53488; t = np.array([4103.0, 4123.2])
rr = np.diff(roemer_min(t, ra, dec) * 60)[0] / np.diff(t)[0]
c, C = fits[101]; pr = c[0] + c[1] * rr; pe = math.sqrt(C[0, 0] + rr ** 2 * C[1, 1] + 2 * rr * C[0, 1])
print(f'R1003 s101: Roemer rate {rr:+.2f} s per day; the other targets predict a drift of {pr:+.1f} +- {pe:.1f} s per day; '
      f'R1003 shows {-28.4 / 2.8788598:+.1f} +- {6.2 / 2.8788598:.1f} (its local period, -28.4 +- 6.2 s per cycle)')
