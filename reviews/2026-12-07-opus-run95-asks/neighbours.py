r"""Gaia DR3 and DR4 sources within a radius of one DR3 source.

    python neighbours.py 5518595477112147072 --radius 5

The target's own DR3 position anchors the cone; the DR4 cone is run at the DR3 position
proper-motion propagated to DR4's reference epoch, so a high-proper-motion neighbour is not
missed. Prints G, BP-RP, parallax and separation, brightest first.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tapschema import login, query          # noqa: E402

DR3_EPOCH, DR4_EPOCH = 2016.0, 2017.5

a = sys.argv[1:]
SRC = a[0]
R = float(a[a.index("--radius") + 1]) if "--radius" in a else 5.0

op = login()
t = query(op, "SELECT ra, dec, pmra, pmdec, phot_g_mean_mag, bp_rp, parallax "
              "FROM gaiadr3.gaia_source WHERE source_id = %s" % SRC)[0]
ra, dec = float(t["ra"]), float(t["dec"])
print("DR3 %s  G %s  BP-RP %s  parallax %s mas" %
      (SRC, t["phot_g_mean_mag"], t["bp_rp"], t["parallax"]))
print("cone radius %.1f arcsec\n" % R)

dt = DR4_EPOCH - DR3_EPOCH
ra4 = ra + (float(t["pmra"] or 0) / 3.6e6 * dt) / math.cos(math.radians(dec))
dec4 = dec + float(t["pmdec"] or 0) / 3.6e6 * dt

for release, cra, cdec in (("gaiadr3", ra, dec), ("gaiadr4", ra4, dec4)):
    rows = query(op, "SELECT source_id, phot_g_mean_mag, bp_rp, parallax, "
                     "DISTANCE(POINT('ICRS', ra, dec), POINT('ICRS', %.9f, %.9f)) * 3600 AS sep "
                     "FROM %s.gaia_source WHERE 1 = CONTAINS(POINT('ICRS', ra, dec), "
                     "CIRCLE('ICRS', %.9f, %.9f, %.9f)) ORDER BY phot_g_mean_mag"
                     % (cra, cdec, release, cra, cdec, R / 3600.0))
    print("%s.gaia_source: %d source(s)" % (release, len(rows)))
    print("  %-20s %7s %7s %9s %7s %s" % ("source_id", "G", "BP-RP", "parallax", 'sep"', "note"))
    for r in rows:
        g = r["phot_g_mean_mag"]
        dg = ""
        if g and t["phot_g_mean_mag"]:
            d = float(g) - float(t["phot_g_mean_mag"])
            dg = "dG %+.2f, flux ratio %.4f" % (d, 10 ** (-0.4 * d)) if d else "target"
        print("  %-20s %7s %7s %9s %7.3f %s" % (r["source_id"], g or "-", r["bp_rp"] or "-",
                                                r["parallax"] or "-", float(r["sep"]), dg))
    print()
