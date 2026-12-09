r"""TIC 209577030: does the eclipse geometry close against Gaia's own numbers?

    python closure.py

The light curve of run 105 gives four shape parameters -- a/R1, the impact
parameter, the radius ratio and the companion's share of the light -- and
nothing about absolute size. Gaia supplies three absolute numbers from
different data: a spectroscopic mass function, a radius and mass from FLAME's
fit to the parallax and photometry, and a surface gravity from GSP-Phot's fit
to the low-resolution spectrum. With a/R1 and Kepler's third law, any one
absolute radius fixes the whole system, so the other two become tests.

The companion's temperature comes out of the shape parameters alone: a
companion of radius k*R1 that carries a fraction L2 of the light must have
k^-2 * L2/(1-L2) times the giant's surface brightness in the TESS band, and
for black bodies that ratio gives T2 from T1.
"""
import math

# run 105's two-disc fit
P = 37.18931
AR1, B, K, L2 = 5.41, 0.43, 0.109, 0.038

# Gaia, three independent handles
FM = 0.16883321          # gaiadr4.nss_two_body_orbit.mass_function
R_FLAME = 14.962515      # gaiadr3.astrophysical_parameters.radius_flame
M_FLAME = 3.2988462      # ... .mass_flame
L_FLAME = 132.4067       # ... .lum_flame, Lsun
TEFF = 5062.583          # ... .teff_gspphot
LOGG_GSP = 2.6839        # ... .logg_gspphot (+0.017 -0.014)
R_GSP = 12.1972          # ... .radius_gspphot

RSUN_AU = 1 / 215.032
LOGG_SUN = 4.4380
YR = 365.25
LAM = 800e-9             # TESS band centre
HCK = 1.438776877e-2     # hc/k, m K


def planck_ratio(t2, t1, lam=LAM):
    x = HCK / lam
    return (math.exp(x / t1) - 1) / (math.exp(x / t2) - 1)


def mtot_from_r1(r1):
    a = AR1 * r1 * RSUN_AU
    return a ** 3 / (P / YR) ** 2


def m2_from_mtot(mtot):
    sini = math.sqrt(1 - (B / AR1) ** 2)
    return (FM * mtot ** 2 / sini ** 3) ** (1 / 3)


print("the companion's temperature, from the shape alone")
need = (L2 / (1 - L2)) / K ** 2
print("  surface-brightness ratio it must have: (L2/(1-L2))/k^2 = %.2f" % need)
lo, hi = TEFF, 30000.0
for _ in range(200):
    mid = (lo + hi) / 2
    if planck_ratio(mid, TEFF) < need:
        lo = mid
    else:
        hi = mid
T2 = (lo + hi) / 2
print("  T1 = %.0f K (GSP-Phot) -> T2 = %.0f K at %.0f nm" % (TEFF, T2, LAM * 1e9))
print("  that is late A / early F, not mid-F: A7V-F0V is 7400-7300 K")

print("\nclosing the system on each absolute radius in turn")
print("  %-26s %-7s %-7s %-7s %-7s %-7s %-7s" % ("R1 from", "R1/Rs", "M_tot", "M1", "M2", "R2/Rs", "logg1"))
for label, r1 in [("FLAME radius", R_FLAME), ("GSP-Phot radius", R_GSP),
                  ("run 105's reading, low", 13.0), ("run 105's reading, high", 14.0)]:
    mtot = mtot_from_r1(r1)
    m2 = m2_from_mtot(mtot)
    m1 = mtot - m2
    print("  %-26s %-7.2f %-7.2f %-7.2f %-7.2f %-7.2f %-7.3f"
          % (label, r1, mtot, m1, m2, K * r1, LOGG_SUN + math.log10(m1) - 2 * math.log10(r1)))

print("\nthe two tests, on FLAME's radius")
mtot = mtot_from_r1(R_FLAME)
m2 = m2_from_mtot(mtot)
m1 = mtot - m2
print("  M1 from a/R1 + Kepler + Gaia's mass function : %.2f Msun" % m1)
print("  M1 from FLAME's own fit                      : %.2f Msun  (%.0f%% apart)"
      % (M_FLAME, 100 * abs(m1 - M_FLAME) / M_FLAME))
print("  logg1 implied                                : %.3f" % (LOGG_SUN + math.log10(m1) - 2 * math.log10(R_FLAME)))
print("  logg1 from GSP-Phot                          : %.3f" % LOGG_GSP)
print("  companion: M2 = %.2f Msun, R2 = %.2f Rsun, T2 = %.0f K" % (m2, K * R_FLAME, T2))
print("  a main-sequence star of %.0f K has about 1.7 Msun and 1.7 Rsun" % T2)

print("\nconsistency of the giant's luminosity")
lum = (R_FLAME ** 2) * (TEFF / 5772.0) ** 4
print("  R = %.2f Rsun at %.0f K gives L = %.0f Lsun; FLAME reports %.0f Lsun"
      % (R_FLAME, TEFF, lum, L_FLAME))
print("  the companion then carries %.1f%% of the bolometric light and %.1f%% in the TESS band"
      % (100 * (K ** 2) * (T2 / TEFF) ** 4 / (1 + (K ** 2) * (T2 / TEFF) ** 4), 100 * L2))
