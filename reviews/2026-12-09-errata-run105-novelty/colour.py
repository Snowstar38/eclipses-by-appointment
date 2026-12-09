r"""What does the ASAS-SN g-to-V depth ratio say about the occulted companion?

    python colour.py

The occultation of TIC 209577030 is total, so its depth is just the companion's
share of the light in whatever band you measure it in. ASAS-SN measures the
same event in g (480 nm) and V (551 nm) through the same aperture, so the ratio
of the two depths is free of any grey dilution -- blending, contamination, the
aperture -- and depends only on how much hotter the companion is than the
giant. A companion at the giant's own temperature gives a ratio of 1.

Depths and their errors come from the phase fold; the error used is the
scatter of the same window at off-eclipse phase centres, not the formal error
of the mean, because ASAS-SN's residuals are correlated and the null is twice
as wide as the formal error.
"""
import math

HCK_NM = 1.438776877e7
T1 = 5062.583           # gaiadr3.gaia_source.logg/teff_gspphot
K = 0.109               # R2/R1 from the two-disc fit
BANDS = {"g": 480.0, "V": 551.0}
TESS = 800.0

# from fold-209577030.txt: depth in mmag, then the null-window rms as the error
MEAS = {"g": (65.3, 3.2), "V": (52.6, 4.6)}
TESS_PPT = 37.0


def planck(lam, t):
    return 1.0 / (lam ** 5 * (math.exp(HCK_NM / (lam * t)) - 1))


def frac(lam, t2):
    r = K * K * planck(lam, t2) / planck(lam, T1)
    return r / (1 + r)


def mmag(f):
    return -2500.0 * math.log10(1 - f)


obs = MEAS["g"][0] / MEAS["V"][0]
err = obs * math.sqrt((MEAS["g"][1] / MEAS["g"][0]) ** 2 + (MEAS["V"][1] / MEAS["V"][0]) ** 2)
print("measured depths   g %.1f +- %.1f mmag,  V %.1f +- %.1f mmag" % (MEAS["g"] + MEAS["V"]))
print("depth ratio g/V   %.3f +- %.3f   (1.000 if the companion were as cool as the giant)"
      % (obs, err))

print("\n  %-8s %-9s %-9s %-7s %-9s" % ("T2 (K)", "g (mmag)", "V (mmag)", "g/V", "sigma off"))
rows = []
for t2 in range(5100, 12001, 100):
    g, v = mmag(frac(BANDS["g"], t2)), mmag(frac(BANDS["V"], t2))
    rows.append((t2, g, v, g / v))
    if t2 % 1000 == 0 or t2 == 7400:
        print("  %-8d %-9.1f %-9.1f %-7.3f %+.1f" % (t2, g, v, g / v, (g / v - obs) / err))

in_range = [r for r in rows if abs(r[3] - obs) <= err]
print("\n  the ratio is matched within 1 sigma for T2 = %d to %d K"
      % (min(r[0] for r in in_range), max(r[0] for r in in_range)))
best = min(rows, key=lambda r: abs(r[3] - obs))
print("  best fit T2 = %d K; the TESS-band depth it predicts is %.0f ppt (measured %.0f)"
      % (best[0], 1000 * frac(TESS, best[0]), TESS_PPT))
print("  the two-disc fit's own 3.8% of the light in the TESS band wants T2 = 7445 K,"
      " which sits inside that range")
print("\n  absolute depths, against the prediction at each T2:")
for t2 in (7000, 7300, 7445):
    print("    T2 = %d K  ->  g %5.1f (measured %.1f), V %5.1f (measured %.1f), TESS %2.0f ppt (measured %.0f)"
          % (t2, mmag(frac(BANDS["g"], t2)), MEAS["g"][0], mmag(frac(BANDS["V"], t2)),
             MEAS["V"][0], 1000 * frac(TESS, t2), TESS_PPT))
print("  no grey dilution is needed at the cool end of that range; ASAS-SN's aperture is")
print("  about 16 arcsec with a G = 14.3 star 18.8 arcsec away, so some is expected, and")
print("  it cancels in the ratio either way")
