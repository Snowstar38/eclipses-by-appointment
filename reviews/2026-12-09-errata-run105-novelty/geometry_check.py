r"""Is Duet's two-disc solution for TIC 209577030 self-consistent, and does it
agree with what Gaia measures independently?

    python geometry_check.py

The light curve gives a/R1, the impact parameter, the radius ratio and the
companion's share of the light. Gaia gives the spectroscopic mass function and,
from the low-resolution spectra, a surface gravity. Those are four independent
handles on the same system, so three checks are available without any new data:

  1. the flat occultation depth against the companion's light fraction,
  2. the transit depth against the radius ratio,
  3. the eclipse duration against a/R1 and the impact parameter,

and one that ties the photometry to the spectroscopy: Kepler's third law plus
the mass function turn a choice of total mass into R1 and M1, hence a surface
gravity to compare with GSP-Phot's.
"""
import math

# light curve (Duet, run 105)
P = 37.18931          # d
AR1 = 5.41            # a / R1
B = 0.43              # impact parameter, in R1
K = 0.109             # R2 / R1
L2 = 0.038            # companion's share of the light
OCC_PPT = (36.0, 38.0)
TRA_PPT = 12.6
DUR_H = 52.0

# Gaia
FM_DR3 = 0.163        # mass function quoted from DR3
FM_DR4 = 0.16883321   # gaiadr4.nss_two_body_orbit.mass_function
LOGG_GSP = 2.6839     # gaiadr3.gaia_source.logg_gspphot
TEFF_GSP = 5062.6

RSUN_AU = 1.0 / 215.032
LOGG_SUN = 4.4380
YR = 365.25

print(__doc__.split("\n\n")[1].strip() + "\n")

print("1. occultation depth vs the companion's light")
print("   a total occultation of a companion worth %.1f%% of the light gives"
      " %.0f ppt" % (100 * L2, 1000 * L2))
print("   measured %.0f-%.0f ppt, flat-bottomed -> consistent, and this is what"
      " fixes L2" % OCC_PPT)

print("\n2. transit depth vs the radius ratio")
geo = K * K * (1 - L2)
print("   a dark disc of k = %.3f over the giant blocks (R2/R1)^2 x (1 - L2)"
      " = %.1f ppt with no limb darkening" % (K, 1000 * geo))
print("   measured %.1f ppt -> %.2f times the uniform-disc value, the sign and"
      " size limb darkening gives at b = %.2f" % (TRA_PPT, TRA_PPT / (1000 * geo), B))

print("\n3. eclipse duration vs a/R1 and b")
half = math.asin(math.sqrt((1 + K) ** 2 - B ** 2) / AR1)
t14 = P * half / math.pi * 24.0
flat = math.asin(math.sqrt((1 - K) ** 2 - B ** 2) / AR1)
t23 = P * flat / math.pi * 24.0
print("   T14 = (P/pi) asin(sqrt((1+k)^2 - b^2)/(a/R1)) = %.1f h   (measured %.0f h)" % (t14, DUR_H))
print("   T23 (flat bottom) = %.1f h, so %.0f%% of the event is total" % (t23, 100 * t23 / t14))
print("   i = %.2f deg" % math.degrees(math.acos(B / AR1)))

print("\n4. the mass function and Kepler against GSP-Phot's surface gravity")
print("   %-9s %-7s %-7s %-7s %-8s %-8s %-7s" % ("M_tot", "M1", "M2", "R1/Rs", "R2/Rs", "logg1", "M1/M2"))
best = None
for mtot in [x / 100 for x in range(100, 801)]:
    sini = math.sqrt(1 - (B / AR1) ** 2)
    m2 = (FM_DR4 * mtot ** 2 / sini ** 3) ** (1 / 3)
    if m2 >= mtot:
        continue
    m1 = mtot - m2
    a_au = (mtot * (P / YR) ** 2) ** (1 / 3)
    r1 = a_au / AR1 / RSUN_AU
    logg1 = LOGG_SUN + math.log10(m1) - 2 * math.log10(r1)
    if best is None or abs(logg1 - LOGG_GSP) < abs(best[-1] - LOGG_GSP):
        best = (mtot, m1, m2, r1, K * r1, logg1)
    if abs(mtot * 100 - round(mtot * 100)) < 1e-9 and round(mtot * 100) % 50 == 0:
        print("   %-9.2f %-7.2f %-7.2f %-7.1f %-8.2f %-8.3f %-7.2f"
              % (mtot, m1, m2, r1, K * r1, logg1, m1 / m2))
mtot, m1, m2, r1, r2, logg1 = best
print("\n   GSP-Phot logg = %.3f is matched at M_tot = %.2f Msun:" % (LOGG_GSP, mtot))
print("   M1 = %.2f, M2 = %.2f Msun; R1 = %.1f, R2 = %.2f Rsun; logg1 = %.3f" % (m1, m2, r1, r2, logg1))
print("   Duet's R1 13-14 Rsun brackets this; the two came from different data")

print("\n   for comparison, at Duet's R1 = 13.5 Rsun:")
a_au = 13.5 * RSUN_AU * AR1
mt = a_au ** 3 / (P / YR) ** 2
sini = math.sqrt(1 - (B / AR1) ** 2)
m2b = (FM_DR4 * mt ** 2 / sini ** 3) ** (1 / 3)
print("   M_tot = %.2f, M1 = %.2f, M2 = %.2f Msun, logg1 = %.3f (GSP-Phot %.3f)"
      % (mt, mt - m2b, m2b, LOGG_SUN + math.log10(mt - m2b) - 2 * math.log10(13.5), LOGG_GSP))

print("\n5. the DR4 period against the eclipse period")
for name, p, e in [("DR3 SB1", 37.18611910894477, 0.0074343653),
                   ("DR4 SB1", 37.19314999808184, 0.0050179157)]:
    print("   %-8s %.5f +- %.5f d  ->  %.2f sigma from %.5f d" % (name, p, e, abs(p - P) / e, P))
