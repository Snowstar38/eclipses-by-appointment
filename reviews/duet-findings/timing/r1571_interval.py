"""R1571: the secondary-minus-primary interval through the 473.8-d timing cycle (timing/r1571_ltt_test.py).
A light-travel delay moves both eclipses alike; a third body close enough to perturb the pair also turns the inner
orbit's apsides, which changes the interval (by (2 P / pi) e cos w to first order). Per sector: mean primary and mean
secondary O - C of timing/r1571-events.csv, their difference, and the outer phase from the template's periastron
(BTJD 2148.1, P_out 473.8 d). Sectors within 0.1 in phase of a catch-up, where the O - C changes by up to 1 min a day
between a primary and the next secondary, are listed but left out of the per-cycle means, as is any sector whose
secondaries sit more than 30 min from its primaries (a failed fit).
Needs numpy, pandas. Run from the repository root; prints what is kept in timing/r1571-interval-output.txt."""
import numpy as np, pandas as pd

P, TP, PO = 9.006620, 2148.1, 473.8
d = pd.read_csv('reviews/duet-findings/timing/r1571-events.csv')
g = d.groupby(['sector', 'kind']).agg(t=('btjd', 'mean'), oc=('oc_min', 'median'), e=('err_min', 'median'),
                                      n=('oc_min', 'size')).reset_index()
p = g[g.kind == 'pri'].set_index('sector'); s = g[g.kind == 'sec'].set_index('sector')
j = p.join(s, lsuffix='_p', rsuffix='_s', how='inner')
j['diff'] = j.oc_s - j.oc_p
j['phase'] = ((j.t_p - TP) / PO) % 1
j['cycle'] = np.floor((j.t_p - TP) / PO).astype(int)
j['near'] = (j.phase < 0.1) | (j.phase > 0.9)
print("sector  BTJD    phase  pri O-C  sec O-C  sec-pri (min; sector medians)")
for k, r in j.iterrows():
    print(f"  {k:3d}  {r.t_p:7.1f}  {r.phase:.2f}  {r.oc_p:+7.2f}  {r.oc_s:+7.2f}  {r['diff']:+7.2f}" + ("  near catch-up" if r.near else ""))
far = j[~j.near & (j['diff'].abs() < 30)]   # s26's secondaries sit 2.7 h off: a failed fit, left out
print("\nsec - pri away from the catch-ups, by outer cycle (cycle 0 begins at periastron BTJD 2148.1):")
for c, x in far.groupby('cycle'):
    print(f"  cycle {c:+d}: {len(x)} sectors, BTJD {x.t_p.min():.0f}-{x.t_p.max():.0f}, median {x['diff'].median():+.2f} min, "
          f"range {x['diff'].min():+.2f} to {x['diff'].max():+.2f}")
b = np.polyfit(far.t_p, far['diff'], 1)
print(f"line through them: {b[0] * 365.25:+.2f} min per year; (2 P / pi) = {2 * P / np.pi * 1440:.0f} min per unit e cos w, "
      f"so e cos w moves by {b[0] * 365.25 / (2 * P / np.pi * 1440):+.1e} per year")
