"""R1571: what the joint three-body model (triples/r1571-nbody-dr4-output.txt, its 'best parameters' line) predicts:
the secondary-minus-primary interval per TESS sector against the observed one, and the primary eclipse O-C through
2028 against the model's own 2019-2024 linear ephemeris. Needs numpy, pandas, rebound (and the model module).
Run from the repository root; prints what is kept in triples/r1571-nbody-dr4-forecast-output.txt."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/triples')
import r1571_nbody_dr4 as N

line = [l for l in open('reviews/duet-findings/triples/r1571-nbody-dr4-output.txt') if l.startswith('best parameters:')][-1]
p = np.array([float(x) for x in line.split(':')[1].split()])
N.T1 = 4900.0
T, lab, _, _ = N.simulate(p)
Tp = T[lab == 1]; Ts = T[lab == 2]
e = N.e.copy()
# model O-C on the observed eclipses, with the fitted linear terms removed as in the fit
rt, rv, ra, cv = N.resid(p, parts=True)
e['res_min'] = rt * N.s
e['model_oc'] = e.oc_min - e.res_min
print('sector medians, secondary minus primary (min; zero point arbitrary): observed, model')
for sec_, g in e.groupby('sector'):
    if (g.kind == 'pri').any() and (g.kind == 'sec').any():
        o = g[g.kind == 'sec'].oc_min.median() - g[g.kind == 'pri'].oc_min.median()
        m = g[g.kind == 'sec'].model_oc.median() - g[g.kind == 'pri'].model_oc.median()
        print(f'  s{sec_:3d} BTJD {g.btjd.mean():7.1f}: {o:+7.2f} {m:+7.2f}')
cyc = np.round((Tp - Tp[0]) / 9.00662); A = np.vstack([np.ones_like(cyc), cyc]).T
w = (Tp > 1760) & (Tp < 3660); c, *_ = np.linalg.lstsq(A[w], Tp[w], rcond=None)
oc = (Tp - A @ c) * 1440
print('\nprimary O-C against the model\'s own 2019-2024 linear ephemeris (min), every 25 d from BTJD 4300:')
for b in range(4300, 4876, 25):
    k = np.argmin(np.abs(Tp - b)); print(f'  BTJD {Tp[k]:.1f}: {oc[k]:+.1f}')
# catch-ups: runs of primaries whose O-C rises by more than 2 min per cycle, after the last TESS sector
d = np.diff(oc); k = np.where((Tp[1:] > 3700) & (d > 2))[0] + 1
groups = np.split(Tp[k], np.where(np.diff(Tp[k]) > 50)[0] + 1)
for g in groups:
    j = np.argmax(np.diff(oc)[k[np.isin(Tp[k], g)] - 1])
    print(f'catch-up after the TESS span: BTJD {g[0]:.0f}-{g[-1]:.0f}, steepest at BTJD {g[j]:.0f}')
