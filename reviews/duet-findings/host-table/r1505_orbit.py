"""R1505 (TIC 429659734): which period and orbit fit the eclipse and the APOGEE velocities together.
Run from the repository root:  python3 reviews/duet-findings/host-table/r1505_orbit.py

Eclipse: Earthshine's fit (earthshine-duration-results.csv): depth 196.8 ppt, T14 2.56 h, no secondary.
Velocities: APOGEE SB2 (Kounkel et al. 2021, J/AJ/162/184 table 1): q = 0.954 +- 0.014, largest
component separation 148.7 km/s from 3 epochs over 24 d (a lower bound on the orbit's largest separation).
Model: two equal limb-darkened disks of equal brightness, radius R each (TIC's combined-light radius
0.947 Rsun gives R = 0.67), total mass M. The depth fixes the impact parameter; the duration fixes the
sky speed at primary conjunction; the velocities set a floor on (K1+K2)(1+|e cos w|); the secondary
is hidden if its impact puts the depth below the 13.7 ppt limit in twins-premise.csv.
"""
import numpy as np
import pandas as pd

G, Msun, Rsun = 6.674e-11, 1.989e30, 6.957e8
r = pd.read_csv('reviews/duet-findings/host-table/earthshine-duration-results.csv').set_index('review_id').loc['R1505']
P = r.P_d * 86400
T14 = r.T14_fit_h * 3600
depth = r.depth_fit_ppt / 1e3
dRV, sec_lim = 148.7e3, 0.0137
u1, u2 = 0.50, 0.20

n = 801
x = np.linspace(-1, 1, n)
X, Y = np.meshgrid(x, x)
r2 = X**2 + Y**2
mu = np.sqrt(np.clip(1 - r2, 0, 1))
I = (1 - u1 * (1 - mu) - u2 * (1 - mu)**2) * (r2 <= 1)
I /= I.sum()
ss = np.linspace(0, 2, 401)
ff = np.array([I[((X - s)**2 + Y**2) <= 1].sum() for s in ss])
smin = np.interp(-2 * depth, -ff, ss)
s_sec = np.interp(-2 * sec_lim, -ff, ss)
print(f"P = {r.P_d} d, depth {r.depth_fit_ppt} ppt, T14 {r.T14_fit_h} h")
print(f"impact at primary conjunction: {smin:.2f} R; secondary hidden if its impact exceeds {s_sec:.2f} R")


def allowed(R, M, Pd=P):
    vc = (2 * np.pi * G * M * Msun / Pd)**(1 / 3)
    vt = 2 * R * Rsun * np.sqrt(4 - smin**2) / T14
    a = (G * M * Msun * Pd**2 / 4 / np.pi**2)**(1 / 3)
    E, W = np.meshgrid(np.linspace(0, 0.95, 951), np.radians(np.arange(0, 360, 1.0)))
    sq = np.sqrt(1 - E**2)
    ok = np.abs((1 + E * np.sin(W)) / sq * vc / vt - 1) < 0.02            # duration
    ok &= vc / sq * (1 + np.abs(E * np.cos(W))) >= dRV                    # velocities
    ok &= smin * (1 + E * np.sin(W)) / (1 - E * np.sin(W)) >= s_sec       # no secondary
    ok &= a * (1 - E) > 3 * R * Rsun                                      # detached at periastron
    return vc, vt, E[ok], np.degrees(W[ok])


print("\nAt P (rows: R per star in Rsun, M total in Msun)")
pool = []
for R in (0.62, 0.67, 0.72, 0.78):
    for M in (1.3, 1.5, 1.7, 2.0):
        vc, vt, e, w = allowed(R, M)
        txt = f"e {e.min():.2f}-{e.max():.2f}" if len(e) else "none"
        print(f"  R={R:.2f} M={M:.1f}: circular speed {vc/1e3:5.1f} km/s, needed sky speed {vt/1e3:5.1f} km/s, {txt}")
for R in (0.62, 0.67, 0.72):
    for M in (1.4, 1.5, 1.6):
        _, _, e, w = allowed(R, M)
        pool.append(np.c_[e, w])
pool = np.vstack(pool)
e, w = pool[:, 0], np.radians(pool[:, 1])
print(f"\nR 0.62-0.72, M 1.4-1.6 (two ~4,800 K dwarfs): e {e.min():.2f}-{e.max():.2f}, "
      f"e sin w {np.min(e*np.sin(w)):.2f}-{np.max(e*np.sin(w)):.2f}, |e cos w| {np.min(abs(e*np.cos(w))):.2f}-{np.max(abs(e*np.cos(w))):.2f}")
wd = np.degrees(w)
print(f"omega {wd.min():.0f}-{wd[wd < 90].max():.0f} or {wd[wd > 90].min():.0f}-{wd.max():.0f} deg "
      f"(periastron 20-70 deg from primary conjunction, not at it: the velocities need |e cos w| > 0)")

print("\nAt 2P (equal dips at phase 0.5 with equal depths and durations: circular)")
for R in (0.67, 0.72):
    vc2 = (2 * np.pi * G * 1.5 * Msun / (2 * P))**(1 / 3)
    print(f"  R={R:.2f} M=1.5: model T14 {2*R*Rsun*np.sqrt(4-smin**2)/vc2/3600:.2f} h against {r.T14_fit_h} h; "
          f"largest separation {vc2/1e3:.0f} km/s against 148.7")
