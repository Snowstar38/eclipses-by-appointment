r"""What do Gaia's three band depths say about the companion occulted by TIC 209577030?

    python t2_bands.py

A total occultation's depth in a band is the companion's share of the light in
that band, so a ratio of depths between two bands is free of every grey factor
-- blending, aperture, contamination, and interstellar extinction, which
multiplies both stars equally on one line of sight and cancels exactly. What is
left depends only on how much hotter the companion is than the giant.

Run 105's ASAS-SN answer used a monochromatic Planck ratio at each band's
effective wavelength. That is fair for g against V, 70 nm apart, and poor for
BP against RP, which are wide and barely overlap, so this integrates each real
passband instead (SVO profiles). Gaia counts photons, so the weighting is
lambda * T(lambda) * B_lambda; the energy weighting is reported beside it as the
systematic it is.

Three measured depths with one free parameter leaves two degrees of freedom, so
the model is tested here rather than merely inverted: T2 is fitted to BP/RP
alone and the G depth it predicts is then compared with the measured one.
"""
import math, os

HCK_NM = 1.438776877e7          # hc/k in nm K
PB = r"C:\Home\tmp\opus-dr4-asks\passbands"
T1 = 5062.583                   # gaiadr3.gaia_source.teff_gspphot
K = 0.109                       # R2/R1, two-disc fit

# depth in fractional flux, with the null-window rms as the error
MEAS = {"G": (0.043391, 0.006974), "BP": (0.050944, 0.009689), "RP": (0.031552, 0.006850)}
FILES = {"G": "GAIA3.G.dat", "BP": "GAIA3.Gbp.dat", "RP": "GAIA3.Grp.dat",
         "g": "SDSS.g.dat", "V": "Johnson.V.dat", "TESS": "TESS.dat"}
ASASSN = {"g": 0.0633, "V": 0.0512}   # run 105: 65.3 and 52.6 mmag as fractions


def passband(name):
    """[(wavelength nm, transmission)] from an SVO two-column ascii profile."""
    out = []
    for line in open(os.path.join(PB, FILES[name])):
        p = line.split()
        if len(p) == 2:
            try:
                out.append((float(p[0]) / 10.0, float(p[1])))
            except ValueError:
                pass
    return out


def planck(lam, t):
    return 1.0 / (lam ** 5 * (math.exp(HCK_NM / (lam * t)) - 1))


BANDS = {n: passband(n) for n in FILES}


def integral(name, t, photon=True):
    """Band-integrated Planck flux, trapezoidal over the real profile."""
    pts = BANDS[name]
    tot = 0.0
    for (l1, t1_), (l2, t2_) in zip(pts, pts[1:]):
        w1 = t1_ * planck(l1, t) * (l1 if photon else 1.0)
        w2 = t2_ * planck(l2, t) * (l2 if photon else 1.0)
        tot += 0.5 * (w1 + w2) * (l2 - l1)
    return tot


def depth(name, t2, photon=True):
    """Companion's share of the light in this band, for a total occultation."""
    r = K * K * integral(name, t2, photon) / integral(name, T1, photon)
    return r / (1 + r)


obs = MEAS["BP"][0] / MEAS["RP"][0]
err = obs * math.hypot(MEAS["BP"][1] / MEAS["BP"][0], MEAS["RP"][1] / MEAS["RP"][0])
print("Gaia DR4 depths (fractional flux, error = null-window rms):")
for b in ("G", "BP", "RP"):
    d, e = MEAS[b]
    print("  %-3s %6.1f +- %.1f ppt   (%6.2f mmag)" % (b, d * 1e3, e * 1e3, -2500 * math.log10(1 - d)))
print("  BP/RP depth ratio  %.3f +- %.3f   (1.000 for a companion as cool as the giant)"
      % (obs, err))
print("  giant Teff %.0f K, R2/R1 %.3f assumed\n" % (T1, K))

print("  %-8s %-9s %-9s %-9s %-8s %-9s" % ("T2 (K)", "G (ppt)", "BP (ppt)", "RP (ppt)", "BP/RP", "sigma off"))
rows = []
for t2 in range(5100, 14001, 25):
    g, bp, rp = (depth(b, t2) for b in ("G", "BP", "RP"))
    rows.append((t2, g, bp, rp, bp / rp))
    if t2 % 1000 == 0:
        print("  %-8d %-9.1f %-9.1f %-9.1f %-8.3f %+.1f"
              % (t2, g * 1e3, bp * 1e3, rp * 1e3, bp / rp, (bp / rp - obs) / err))

ok = [r for r in rows if abs(r[4] - obs) <= err]
best = min(rows, key=lambda r: abs(r[4] - obs))
print("\n  BP/RP alone: best fit T2 = %d K, matched within 1 sigma over %d-%d K"
      % (best[0], min(r[0] for r in ok), max(r[0] for r in ok)))

# the test: G was not used in the fit
gp = best[1]
gm, ge = MEAS["G"]
print("  the G depth that fit predicts: %.1f ppt against %.1f +- %.1f measured  (%+.1f sigma)"
      % (gp * 1e3, gm * 1e3, ge * 1e3, (gp - gm) / ge))
for t2 in (min(r[0] for r in ok), max(r[0] for r in ok)):
    print("      at %5d K (1 sigma edge): G %.1f ppt  (%+.1f sigma)"
          % (t2, depth("G", t2) * 1e3, (depth("G", t2) - gm) / ge))

print("\n  energy weighting instead of photon, as the systematic:")
rows_e = [(t2, depth("BP", t2, False) / depth("RP", t2, False)) for t2 in range(5100, 14001, 25)]
be = min(rows_e, key=lambda r: abs(r[1] - obs))
print("      best fit T2 = %d K (photon %d K), a %+d K shift" % (be[0], best[0], be[0] - best[0]))

print("\n  run 105's ASAS-SN g and V, the same passbands integrated rather than monochromatic:")
obs2 = ASASSN["g"] / ASASSN["V"]
rows2 = [(t2, depth("g", t2) / depth("V", t2)) for t2 in range(5100, 14001, 25)]
b2 = min(rows2, key=lambda r: abs(r[1] - obs2))
print("      g/V %.3f measured -> T2 = %d K (monochromatic g/V gave 7300 K)" % (obs2, b2[0]))
print("\n  TESS-band depth predicted at the BP/RP fit: %.1f ppt (Duet measures 37)"
      % (depth("TESS", best[0]) * 1e3))
