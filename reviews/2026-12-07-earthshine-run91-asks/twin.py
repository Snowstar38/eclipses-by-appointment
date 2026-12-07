"""TIC 290964686: test whether each single-lined DR4 epoch matches one of the two giants on the eclipse ephemeris,
with DR3's SB2 amplitudes (K1 54.60, K2 55.21 km/s), gamma free; also the blend (light-weighted mean) hypothesis."""
import csv, numpy as np
P, T0, K1, K2 = 22.24386, 3108.1700, 54.60, 55.21
r = list(csv.DictReader(open('r290964686.csv')))
t = np.array([float(x['obs_time_rv']) for x in r]) - 1802.5; v = np.array([float(x['radial_velocity']) for x in r])
e = np.array([float(x['radial_velocity_error']) for x in r]); ph = ((t - T0)/P) % 1; s = np.sin(2*np.pi*ph)
best = None
for g in np.arange(-80, 0, 0.01):
    d = np.minimum(np.abs(v - (g - K1*s)), np.abs(v - (g + K2*s)))
    c = np.sum((d/np.hypot(e, 3))**2)
    if best is None or c < best[0]: best = (g, c)
g = best[0]
print(f'one-star-per-epoch: gamma {g:.2f}, chi2 {best[1]:.1f} for {len(t)-1} dof (errors inflated by 3 km/s in quadrature)')
for ti, p, vi, ei in zip(t, ph, v, e):
    a, b = g - K1*np.sin(2*np.pi*p), g + K2*np.sin(2*np.pi*p)
    print(f'  BTJD {ti:8.2f} phase {p:.3f}  Gaia {vi:7.2f} +- {ei:.2f}   star1 {a:7.2f}  star2 {b:7.2f}   nearest off by {min(abs(vi-a), abs(vi-b)):5.2f}')
print(f'blend hypothesis: velocities would sit within ~{0.02*55:.0f} km/s of gamma; observed spread {v.std():.1f} km/s')
