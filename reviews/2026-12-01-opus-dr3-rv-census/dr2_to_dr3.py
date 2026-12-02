"""Resolve the five master-table ids that are DR2, not DR3.

`catalogue/systems-table.csv` has a column `gaia_dr3_source_id`, and five R rows
carry a value that gaiadr3.gaia_source does not hold while gaiadr2.gaia_source
holds all five. Rather than trust a position match alone, two independent
answers have to agree: Gaia's own published DR2-to-DR3 neighbour table, and the
nearest DR3 source to the DR2 position within 3".

The first version also required G within 0.1 mag and called three of the five a
disagreement. The gate was wrong, not the match: every row here is an eclipsing
binary, G is a mean over epochs, and DR2 and DR3 recalibrated it separately, so
a tenth of a magnitude is ordinary. The brightness difference is now reported
beside each row instead of deciding it.
"""
import csv
from pull_all import tap, COLS

DR2 = {"R1436": 2732907520309644544, "R1495": 2589744711166358016,
       "R1637": 6013942503556788480, "R1795": 6383338694926076416,
       "R973": 57886508361387904}

out = []
for rid, dr2 in sorted(DR2.items()):
    src = tap("SELECT source_id,ra,dec,phot_g_mean_mag FROM gaiadr2.gaia_source "
              "WHERE source_id = %d" % dr2, "d2-%s" % rid)[0]
    # 1. Gaia's own crossmatch, which is a catalogue fact and not a guess.
    nb = tap("SELECT dr3_source_id, angular_distance, magnitude_difference "
             "FROM gaiadr3.dr2_neighbourhood WHERE dr2_source_id = %d "
             "ORDER BY angular_distance" % dr2, "nb-%s" % rid)
    # 2. An independent cone on the DR2 position.
    cone = tap("SELECT %s, DISTANCE(POINT('ICRS',ra,dec),"
               "POINT('ICRS',%.9f,%.9f))*3600 AS sep FROM gaiadr3.gaia_source "
               "WHERE 1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',%.9f,%.9f,"
               "3.0/3600)) ORDER BY sep" % (COLS, src["ra"], src["dec"],
                                            src["ra"], src["dec"]),
               "cone3-%s" % rid)
    near = cone[:1]
    xm = str(nb[0]["dr3_source_id"]) if nb else ""
    pos = str(near[0]["source_id"]) if near else ""
    agree = bool(xm) and xm == pos
    dg = (near[0]["phot_g_mean_mag"] - src["phot_g_mean_mag"]
          if near and near[0]["phot_g_mean_mag"] != "" else float("nan"))
    print("%-6s DR2 %-20s | neighbourhood %-20s %.3f\" dG %+.3f | nearest in 3\" "
          "%-20s %.3f\" (%d there) dG %+.3f | %s"
          % (rid, src["source_id"], xm or "-", nb[0]["angular_distance"] if nb else 0,
             nb[0]["magnitude_difference"] if nb else 0, pos or "-",
             near[0]["sep"] if near else 0, len(cone), dg,
             "AGREE" if agree else "DISAGREE -- leave it"))
    out.append({"review_id": rid, "tabled_id_is_dr2": src["source_id"],
                "dr2_ra": src["ra"], "dr2_dec": src["dec"],
                "dr2_g": src["phot_g_mean_mag"],
                "dr3_from_neighbourhood": xm,
                "neighbourhood_rows": len(nb),
                "neighbourhood_arcsec": (nb[0]["angular_distance"] if nb else ""),
                "neighbourhood_dmag": (nb[0]["magnitude_difference"] if nb else ""),
                "dr3_from_cone": pos,
                "cone_sep_arcsec": (near[0]["sep"] if near else ""),
                "cone_g": (near[0]["phot_g_mean_mag"] if near else ""),
                "cone_minus_dr2_g": ("%+.3f" % dg if dg == dg else ""),
                "sources_in_3_arcsec": len(cone),
                "agree": agree})

with open("dr2-ids-resolved.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0]))
    w.writeheader()
    w.writerows(out)
print()
print("%d of %d resolved by two independent methods that agree" %
      (sum(1 for r in out if r["agree"]), len(out)))
