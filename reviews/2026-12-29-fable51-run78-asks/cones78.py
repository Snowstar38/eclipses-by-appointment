"""Catalogue cones for the run 78 stars at VizieR's Harvard mirror (SIMBAD's mirrors were down).
    python cones78.py > cones78.txt
Reads stars.csv (label, ra, dec); for each star lists every row within 60 arcsec of VSX
(B/vsx/vsx), ASAS-SN variables (II/366), IJspeert 2024 (J/A+A/691/A242), Prsa 2022
(J/ApJS/258/16) and Kostov 2025 tables (J/ApJS/279/50), and tries SIMBAD at Harvard and CDS.
"""
import csv, sys, urllib.parse, urllib.request
VIZ = "https://vizier.cfa.harvard.edu/viz-bin/asu-tsv"
UA = {"User-Agent": "house-fable51"}
CATS = [("VSX", "B/vsx/vsx"), ("ASAS-SN II/366", "II/366"), ("IJspeert 2024", "J/A+A/691/A242"),
        ("Prsa 2022", "J/ApJS/258/16"), ("Kostov 2025", "J/ApJS/279/50")]
def asu(src, ra, dec, rs=60):
    q = urllib.parse.urlencode({"-source": src, "-c": f"{ra} {dec}", "-c.rs": rs, "-out.max": 20, "-out.add": "_r"})
    r = urllib.request.urlopen(urllib.request.Request(VIZ + "?" + q, headers=UA), timeout=120)
    lines = [l for l in r.read().decode("utf-8", "replace").splitlines() if l and not l.startswith("#")]
    # asu-tsv: header line, units line, dashes line, then rows; several tables may follow one another
    out, hdr = [], None
    for l in lines:
        if set(l) <= set("-\t"):
            continue
        if hdr is None:
            hdr = l.split("\t"); continue
        if l.startswith(hdr[0] + "\t") or l == "\t".join(hdr):
            continue
        out.append(l)
    return hdr, out
def simbad(ra, dec, rs=60):
    q = ("SELECT main_id, otype, sp_type, DISTANCE(POINT('ICRS', ra, dec), POINT('ICRS', %f, %f))*3600 AS sep "
         "FROM basic WHERE CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', %f, %f, %f))=1" % (ra, dec, ra, dec, rs / 3600))
    for host in ("https://simbad.cfa.harvard.edu", "https://simbad.cds.unistra.fr"):
        try:
            body = urllib.parse.urlencode({"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}).encode()
            r = urllib.request.urlopen(urllib.request.Request(host + "/simbad/sim-tap/sync", data=body, headers=UA), timeout=60)
            return host, r.read().decode("utf-8", "replace").strip()
        except Exception as e:
            err = f"{host}: {e!r}"
    return None, err
for s in csv.DictReader(open("stars.csv")):
    print(f"=== {s['label']} TIC {s['tic']} Gaia {s['gaia_dr3']} ({s['ra']}, {s['dec']}) G {s['G']}")
    host, txt = simbad(float(s["ra"]), float(s["dec"]))
    print(f"  SIMBAD [{host}]: " + (txt.replace("\n", "\n    ") if host else "unavailable: " + txt))
    for name, src in CATS:
        try:
            hdr, rows = asu(src, float(s["ra"]), float(s["dec"]))
            print(f"  {name}: {len(rows)} row(s)" + (f"  cols {hdr[:8]}" if rows else ""))
            for r in rows:
                print("    " + r[:300])
        except Exception as e:
            print(f"  {name}: error {e!r}")
    sys.stdout.flush()
