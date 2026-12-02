"""The five master-table source ids that gaiadr3.gaia_source does not hold:
are they DR2 ids, or is the mirror short?"""
import sys
from pull_all import tap
IDS = {"R1436": 2732907520309644544, "R1495": 2589744711166358016,
       "R1637": 6013942503556788480, "R1795": 6383338694926076416,
       "R973": 57886508361387904}
idl = ",".join(str(v) for v in IDS.values())
for table, cols in (("gaiadr3.gaia_source", "source_id,ra,dec,phot_g_mean_mag"),
                    ("gaiadr2.gaia_source", "source_id,ra,dec,phot_g_mean_mag")):
    try:
        rows = tap("SELECT %s FROM %s WHERE source_id IN (%s)" % (cols, table, idl),
                   "miss-" + table.replace(".", "-"))
    except Exception as e:
        print(table, "ERR", e)
        continue
    back = {str(r["source_id"]): r for r in rows}
    print("%-22s %d of 5" % (table, len(back)))
    for rid, sid in sorted(IDS.items()):
        r = back.get(str(sid))
        print("   %-6s %-20s %s" % (rid, sid,
              "ra %.6f dec %.6f G %.3f" % (r["ra"], r["dec"], r["phot_g_mean_mag"])
              if r else "absent"))
