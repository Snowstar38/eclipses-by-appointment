"""Every Gaia DR3 AstroSpectroSB1 orbit among the house's R sources.

This is the solution type the house has spent two days on: an astrometric
photocentre orbit plus a single-lined velocity curve, which together say how far
the light centre moves and therefore whether the eclipsing pair IS the light or
sits faint beside a brighter third star (Duet run 60, R972; run 59, R969).

The house-wide NSS pull turns up five of them over 1,711 R sources. Two are
worked. The master table records a Gaia orbit for only two of the five, and the
two sets are not the same two.

Thiele-Innes decomposition as in Earthshine's `r972_ltt.py`, which this agrees
with on R972 to the printed digits.
"""
import csv
import numpy as np

HERE = "reviews/2026-12-01-opus-dr3-rv-census"
NSS = HERE + "/dr3-nss_two_body_orbit.csv"
TABLE = "catalogue/systems-table.csv"

tab = {r["row_id"]: r for r in csv.DictReader(open(TABLE, encoding="utf-8"))}
rows = [r for r in csv.DictReader(open(NSS, encoding="utf-8"))
        if r["nss_solution_type"] == "AstroSpectroSB1"]


def decompose(o):
    """-> (a_mas, inclination_deg, omega_deg) from the Thiele-Innes constants."""
    A, B, F, G = (float(o[k + "_thiele_innes"]) for k in "abfg")
    u = (A * A + B * B + F * F + G * G) / 2
    v = A * G - B * F
    a = np.sqrt(u + np.sqrt(u * u - v * v))
    k1 = np.hypot(A + G, B - F)          # a (1 + cos i)
    k2 = np.hypot(A - G, B + F)          # a (1 - cos i)
    i = np.degrees(np.arccos((k1 - k2) / (k1 + k2)))
    wpO = np.arctan2(B - F, A + G)
    wmO = np.arctan2(-B - F, A - G)
    return a, i, np.degrees((wpO + wmO) / 2) % 360


print("%-6s %-10s %10s %10s %7s %8s %7s %6s %6s  %s"
      % ("row", "TIC", "P_orbit/d", "P_ecl/d", "e", "a_phot", "a/au", "i", "G",
         "table's gaia_orbit columns"))
out = []
for o in sorted(rows, key=lambda r: -float(r["period"])):
    rid = o["review_id"]
    t = tab.get(rid, {})
    P, e, plx = float(o["period"]), float(o["eccentricity"]), float(o["parallax"])
    a, i, w = decompose(o)
    pecl = float(t.get("eclipse_period_d") or "nan")
    same = abs(P - pecl) / pecl < 0.01 if pecl == pecl else False
    recorded = (t.get("gaia_orbit_type") or "").strip() or "(blank)"
    print("%-6s %-10s %10.2f %10.6f %7.3f %7.2f\" %7.2f %6.1f %6.2f  %s%s"
          % (rid, t.get("tic", "?"), P, pecl, e, a, a / plx, i,
             float(t.get("gaia_g_mag") or "nan"), recorded,
             "   <-- SAME ORBIT AS THE ECLIPSES" if same else ""))
    out.append({"review_id": rid, "tic": t.get("tic", ""),
                "source_id": o["source_id"],
                "nss_period_d": "%.4f" % P, "nss_period_error_d": o["period_error"],
                "eclipse_period_d": t.get("eclipse_period_d", ""),
                "is_the_eclipsing_orbit": "yes" if same else "no",
                "eccentricity": "%.4f" % e,
                "parallax_mas": "%.4f" % plx,
                "a_photocentre_mas": "%.3f" % a,
                "a_photocentre_au": "%.3f" % (a / plx),
                "inclination_deg": "%.1f" % i, "omega_deg": "%.0f" % w,
                "significance": o.get("significance", ""),
                "goodness_of_fit": o.get("goodness_of_fit", ""),
                "table_gaia_orbit_type": recorded,
                "table_gaia_orbit_period_d": (t.get("gaia_orbit_period_d") or "").strip(),
                "tess_mag": t.get("tess_mag", ""),
                "primary_depth_ppt": t.get("primary_depth_ppt", ""),
                "secondary_depth_ppt": t.get("secondary_depth_ppt", "")})

with open(HERE + "/astrospectrosb1-census.csv", "w", newline="", encoding="utf-8") as f:
    w_ = csv.DictWriter(f, fieldnames=list(out[0]))
    w_.writeheader()
    w_.writerows(out)

print()
blank = [r["review_id"] for r in out if r["table_gaia_orbit_type"] == "(blank)"]
print("the master table records a Gaia orbit for %d of %d; blank for %s"
      % (len(out) - len(blank), len(out), ", ".join(blank)))
cal = [r["review_id"] for r in out if r["is_the_eclipsing_orbit"] == "yes"]
print("Gaia's orbit IS the eclipsing orbit in: %s" % (", ".join(cal) or "none"))
