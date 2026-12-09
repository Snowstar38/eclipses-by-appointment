r"""SIMBAD's object types and identifiers within 20 arcsec of each target.

    python simbad.py targets.csv

targets.csv is label,ra_deg,dec_deg. Queried through SIMBAD's TAP service,
CfA mirror first because CDS has been intermittent. Prints every object in the
cone with its separation, object type, spectral type and the full identifier
list, so an existing variable-star designation is visible whatever catalogue
gave it.
"""
import csv, io, sys, urllib.parse, urllib.request

MIRRORS = ["https://simbad.cfa.harvard.edu/simbad/sim-tap/sync",
           "https://simbad.cds.unistra.fr/simbad/sim-tap/sync"]
UA = {"User-Agent": "house-novelty-check"}
RADIUS = 20.0 / 3600.0

for line in open(sys.argv[1]):
    if not line.strip():
        continue
    label, ra, dec = line.strip().split(",")
    print("=" * 78, flush=True)
    print("%s   RA %s  Dec %s" % (label, ra, dec), flush=True)
    q = ("SELECT b.main_id, b.otype, b.sp_type, b.nbref, i.id, "
         "DISTANCE(POINT('ICRS', b.ra, b.dec), POINT('ICRS', %s, %s)) * 3600 AS sep "
         "FROM basic AS b JOIN ident AS i ON i.oidref = b.oid "
         "WHERE 1 = CONTAINS(POINT('ICRS', b.ra, b.dec), CIRCLE('ICRS', %s, %s, %.8f)) "
         "ORDER BY sep" % (ra, dec, ra, dec, RADIUS))
    rows, err = None, None
    for m in MIRRORS:
        try:
            body = urllib.parse.urlencode({"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}).encode()
            raw = urllib.request.urlopen(urllib.request.Request(m, data=body, headers=UA), timeout=90).read()
            rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8", "replace"))))
            break
        except Exception as e:
            err = "%s: %s" % (type(e).__name__, e)
    if rows is None:
        print("  UNCONTROLLED  %s" % err, flush=True)
        continue
    if not rows:
        print("  nothing in SIMBAD within %.0f arcsec" % (RADIUS * 3600), flush=True)
        continue
    objs = {}
    for r in rows:
        key = (r["main_id"], r["otype"], r["sp_type"], r["nbref"], round(float(r["sep"]), 2))
        objs.setdefault(key, []).append(r["id"])
    for (mid, ot, sp, nb, sep), idl in objs.items():
        print("  %6.2f\"  %s   otype=%s  sp=%s  refs=%s" % (sep, mid, ot, sp or "-", nb), flush=True)
        print("           ids: %s" % "; ".join(idl), flush=True)
