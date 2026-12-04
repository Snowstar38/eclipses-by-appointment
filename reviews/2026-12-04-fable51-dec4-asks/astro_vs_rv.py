"""Photocentre orbit against the primary's spectroscopic orbit, for sources with a DR4
astrometric solution and a DR3/DR4 SB1.

    python astro_vs_rv.py gaia_tap.txt > astro_vs_rv.txt

For each source with a DR4 Orbital or AstroSpectroSB1 row, takes a0 (semi_major_axis, mas),
parallax and inclination from it and K1, P, e from the DR4 SB1-type row if there is one, else
the DR3 SB1. a1 = K1 P sqrt(1-e^2) / (2 pi sin i) is the primary's orbit; a0 the photocentre's.
With B = M2/(M1+M2) and beta = L2/(L1+L2) in G, a0 = a_rel (B - beta) and a1 = a_rel B, so
a0/a1 = 1 - beta/B: a dark companion gives 1, a luminous one less. Also prints the mass
function and the companion mass at the astrometric inclination for a few primary masses."""
import ast, math, sys

AU_KM = 149597870.7
sect, rows = None, {}
for line in open(sys.argv[1], encoding="utf-8"):
    line = line.rstrip("\n")
    if line and not line.startswith(" ") and not line.startswith("="):
        sect = line.strip()
    elif line.strip().startswith("[") and sect in ("gaiadr3.nss_two_body_orbit", "gaiadr4.nss_two_body_orbit"):
        lab, _, d = line.strip().partition("] ")
        rows.setdefault(lab[1:], {}).setdefault(sect, []).append(ast.literal_eval(d))


def m2_for(f, i_deg, m1):
    s3 = math.sin(math.radians(i_deg)) ** 3
    lo, hi = 1e-3, 50.0
    for _ in range(100):
        m = 0.5 * (lo + hi)
        if m ** 3 * s3 / (m1 + m) ** 2 < f:
            lo = m
        else:
            hi = m
    return 0.5 * (lo + hi)


for lab, tabs in rows.items():
    astro = [r for r in tabs.get("gaiadr4.nss_two_body_orbit", []) if r.get("semi_major_axis") and r.get("inclination")]
    if not astro:
        continue
    sb = [r for r in tabs.get("gaiadr4.nss_two_body_orbit", []) if r.get("semi_amplitude_primary") and r.get("solution_type") in ("SB1", "AstroSpectroSB1")]
    src = "DR4"
    if not sb:
        sb = tabs.get("gaiadr3.nss_two_body_orbit", []); src = "DR3"
    if not sb:
        continue
    s = sb[0]
    K1, P, e = float(s["semi_amplitude_primary"]), float(s["period"]), float(s["eccentricity"])
    f = 1.0361e-7 * K1 ** 3 * P * (1 - e ** 2) ** 1.5
    for a in astro:
        a0_mas, a0_err = float(a["semi_major_axis"]), float(a["semi_major_axis_error"])
        plx, i, i_err = float(a["parallax"]), float(a["inclination"]), float(a["inclination_error"])
        a0 = a0_mas / plx
        a1 = K1 * P * 86400 * math.sqrt(1 - e ** 2) / (2 * math.pi * math.sin(math.radians(i))) / AU_KM
        ratio = a0 / a1
        print("%s  %s (DR4, sig %s)  with K1 %.2f km/s P %.4f d e %.3f (%s)" % (lab, a["solution_type"], a.get("significance"), K1, P, e, src))
        print("   a0 = %.4f +- %.4f mas = %.4f AU   i = %.1f +- %.1f deg   a1 = %.4f AU   a0/a1 = %.2f +- %.2f  (1 - beta/B)" %
              (a0_mas, a0_err, a0, i, i_err, a1, ratio, ratio * a0_err / a0_mas))
        print("   f(M) = %.3f Msun; M2 at this i for M1 = 1.0 / 1.4 / 2.0 / 3.0 Msun: %.2f / %.2f / %.2f / %.2f" %
              (f, m2_for(f, i, 1.0), m2_for(f, i, 1.4), m2_for(f, i, 2.0), m2_for(f, i, 3.0)))
        for m1 in (1.0, 1.4, 2.0):
            m2 = m2_for(f, i, m1); B = m2 / (m1 + m2); beta = B * (1 - ratio)
            print("   M1 %.1f: q %.2f, B %.2f, beta = L2/(L1+L2) in G = %.2f" % (m1, m2 / m1, B, beta))
        print()
