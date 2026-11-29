"""R1648 (TIC 81636486): the LAMOST double-lined orbit, the eclipse depth and the eclipse duration together.
Run from the repository root:  python3 reviews/duet-findings/host-table/r1648_orbit.py

Velocities: LAMOST SB2 orbit of this row's own Gaia DR3 source (Guo et al. 2025, matched by errata from
the house's cached VizieR tables): P_spec = 11.903 +- 0.624 d, e = 0.25 +- 0.14, K1 = 61.85, K2 = 63.86 km/s,
q = 0.969, component magnitude difference 0.1. The values are typed in below.
Eclipse: Earthshine's fit (earthshine-pop-results-855.csv): depth 48.6 ppt, T14 2.46 h, no secondary;
secondary limit 3.9 ppt (invisible-secondary-test.csv).

Two results need no stellar model:
  1. The sky speed at primary conjunction is (K1 + K2)(1 + e sin w) / sin i, so the duration gives
     R * sqrt(4 - s^2) = (K1 + K2)(1 + e sin w) T14 / 2 for two equal stars of radius R at impact s (in R).
  2. M sin^3 i = 1.0361e-7 (1 - e^2)^1.5 (K1 + K2)^3 P[d] Msun.
Model: two limb-darkened disks of radius R, light ratio 0.91 (dmag 0.1); the deeper eclipse covers the brighter star.
"""
import numpy as np
import pandas as pd

hd = 'reviews/duet-findings/host-table/'
r = pd.read_csv(hd + 'earthshine-pop-results-855.csv').set_index('review_id').loc['R1648']
lim = pd.read_csv(hd + 'invisible-secondary-test.csv').set_index('review_id').loc['R1648', 'sec_limit_ppt'] / 1e3
P, Pd = r.P_d * 86400, r.P_d
K = (61.85 + 63.86) * 1e3
e_lam, e_lam_err = 0.25, 0.14
depth = r.depth_fit_ppt / 1e3
T14 = r.T14_fit_h * 3600
Rsun = 6.957e8
u1, u2 = 0.45, 0.20                       # quadratic limb darkening, ~5900 K dwarf in the TESS band
Lb = 1 / (1 + 10**(-0.4 * 0.1))           # brighter star's share of the light

n = 801
x = np.linspace(-1, 1, n)
X, Y = np.meshgrid(x, x)
r2 = X**2 + Y**2
mu = np.sqrt(np.clip(1 - r2, 0, 1))
I = (1 - u1 * (1 - mu) - u2 * (1 - mu)**2) * (r2 <= 1)
I /= I.sum()
ss = np.linspace(0, 2, 401)
ff = np.array([I[((X - s)**2 + Y**2) <= 1].sum() for s in ss])     # fraction of one disk's light covered
s_pri = np.interp(-depth / Lb, -ff, ss)
s_sec = np.interp(-lim / (1 - Lb), -ff, ss)
print(f"P = {Pd} d, depth {r.depth_fit_ppt} ppt, T14 {r.T14_fit_h} h (T23/T14 {r.T23_over_T14}), K1+K2 = {K/1e3:.2f} km/s")
print(f"primary impact s = {s_pri:.3f} R (grazing; the brighter star loses {depth/Lb*1e3:.0f} ppt of its own light)")
print(f"secondary hidden if its impact exceeds {s_sec:.3f} R (limit {lim*1e3:.1f} ppt)")

print("\n1. Dynamical mass and size of the orbit against e")
for e in (0.0, 0.11, 0.25, 0.39, 0.5, 0.6):
    msin3 = 1.0361e-7 * (1 - e**2)**1.5 * (K / 1e3)**3 * Pd
    asini = K * P * np.sqrt(1 - e**2) / (2 * np.pi) / Rsun
    print(f"  e = {e:.2f}: M sin^3 i = {msin3:.2f} Msun ({msin3/1.969:.2f} + {msin3*0.969/1.969:.2f}), a sin i = {asini:.1f} Rsun")

chord = np.sqrt(4 - s_pri**2)
R0 = K * T14 / 2 / chord / Rsun
print(f"\n2. Duration: R = {R0:.3f} (1 + e sin w) Rsun per star at sin i = 1")
for R in (0.80, 0.90, 1.00, 1.03, 1.10):
    print(f"  R = {R:.2f} Rsun needs e sin w = {R/R0-1:+.2f}")

print("\n3. Self-consistent orbits: main-sequence stars of mass M_tot(e)/2 and R = (M/Msun)^0.8 to ^0.95,")
print("   e sin w from the duration, the secondary hidden, e from LAMOST as a Gaussian prior")
E, W = np.meshgrid(np.linspace(0, 0.9, 901), np.radians(np.arange(0, 360, 0.5)))
es = E * np.sin(W)
Mtot = 1.0361e-7 * (1 - E**2)**1.5 * (K / 1e3)**3 * Pd
out = []
for beta in (0.8, 0.95):
    for tol in (0.05, 0.10):                    # duration uncertainty (fractional) allowed
        R = (Mtot / 1.969)**beta
        Rneed = R0 * (1 + es)
        ok = np.abs(R / Rneed - 1) < tol
        ok &= s_pri * (1 + es) / (1 - es) >= s_sec            # the other conjunction is farther and misses
        wgt = np.exp(-0.5 * ((E - e_lam) / e_lam_err)**2) * ok
        ee, xs = E[ok], es[ok]
        print(f"  beta {beta}, duration within {tol:.0%}: e {ee.min():.2f}-{ee.max():.2f}, e sin w {xs.min():+.2f} to {xs.max():+.2f}, "
              f"M_tot {Mtot[ok].min():.2f}-{Mtot[ok].max():.2f}; LAMOST-weighted e {np.sum(wgt*E)/wgt.sum():.2f}, "
              f"e sin w {np.sum(wgt*es)/wgt.sum():+.2f}")
        out.append(dict(beta=beta, tol=tol, e_min=ee.min(), e_max=ee.max(), esinw_min=xs.min(), esinw_max=xs.max(),
                        e_weighted=np.sum(wgt * E) / wgt.sum(), esinw_weighted=np.sum(wgt * es) / wgt.sum()))
print("\n  e sin w > 0: the observed eclipse is the near conjunction, as the missing secondary requires.")
print("\n   adding the temperature: the combined 5872 K needs two dwarfs of 0.9-1.2 Msun each (M_tot 1.8-2.4)")
for beta in (0.8, 0.95):
    R = (Mtot / 1.969)**beta
    ok = (np.abs(R / (R0 * (1 + es)) - 1) < 0.10) & (s_pri * (1 + es) / (1 - es) >= s_sec) & (Mtot >= 1.8) & (Mtot <= 2.4)
    w_ = np.degrees(W[ok])
    print(f"  beta {beta}: e {E[ok].min():.2f}-{E[ok].max():.2f}, e sin w {es[ok].min():+.2f} to {es[ok].max():+.2f}, "
          f"w {w_.min():.0f}-{w_.max():.0f} deg, M_tot {Mtot[ok].min():.2f}-{Mtot[ok].max():.2f}, R {R[ok].min():.2f}-{R[ok].max():.2f} Rsun; "
          f"LAMOST e {e_lam} +- {e_lam_err} is {(E[ok].min()-e_lam)/e_lam_err:.1f} sigma below the lowest")
    out.append(dict(beta=beta, tol=0.10, teff_cut=True, e_min=E[ok].min(), e_max=E[ok].max(), esinw_min=es[ok].min(),
                    esinw_max=es[ok].max(), e_weighted=np.nan, esinw_weighted=np.nan))

print("\n4. The stars against the TIC: TIC combined-light radius 1.461 Rsun and Teff 5872 K imply two stars of")
print(f"   {1.461/np.sqrt(1+10**(-0.4*0.1)):.2f} and {1.461*np.sqrt(10**(-0.4*0.1)/(1+10**(-0.4*0.1))):.2f} Rsun; "
      f"that size needs e sin w = {1.461/np.sqrt(1+10**(-0.4*0.1))/R0-1:+.2f}")

print("\n5. At 2P = 23.79 d the spectroscopic period is 19 sigma away, and twins at 2P would need a circular orbit:")
v2 = K * (Pd / (2 * Pd))**(1 / 3)
print(f"   circular sky speed {v2/1e3:.1f} km/s for the same masses -> R = {v2*T14/2/chord/Rsun:.2f} Rsun from the duration")
pd.DataFrame(out).round(3).to_csv(hd + 'r1648-orbit.csv', index=False)
