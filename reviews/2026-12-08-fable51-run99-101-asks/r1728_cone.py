"""Which star near TIC 37156605 (R1728) is the 0.716-d eclipser?

    python r1728_cone.py > r1728-cone.txt

Gaia DR3 sources within 60 arcsec of the catalogue position (ESA TAP), joined to
gaiadr3.vari_eclipsing_binary; then the MAST TIC entry at the eclipser and the
VizieR copy of VSX (Harvard mirror) within the same radius.
"""
import csv
import json
import urllib.parse
import urllib.request

UA = {"User-Agent": "house-fable51"}
ESA = "https://gea.esac.esa.int/tap-server/tap/sync"
RA, DEC = 90.83558333, -24.48511111  # TIC 37156605, from overview/systems.csv


def tap(q):
    body = urllib.parse.urlencode({"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}).encode()
    r = urllib.request.urlopen(urllib.request.Request(ESA, data=body, headers=UA), timeout=180)
    return list(csv.DictReader(r.read().decode().splitlines()))


rows = tap(f"""SELECT source_id, ra, dec, phot_g_mean_mag, phot_bp_mean_mag, phot_rp_mean_mag, parallax, ruwe, phot_variable_flag,
 DISTANCE(POINT('ICRS', ra, dec), POINT('ICRS', {RA}, {DEC}))*3600 AS sep
 FROM gaiadr3.gaia_source WHERE 1=CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', {RA}, {DEC}, 60.0/3600)) ORDER BY sep""")
print(f"{len(rows)} Gaia DR3 sources within 60 arcsec of TIC 37156605 ({RA}, {DEC})")
for r in rows:
    bprp = float(r["phot_bp_mean_mag"] or "nan") - float(r["phot_rp_mean_mag"] or "nan")
    print(f"  {r['source_id']:>20} sep {float(r['sep']):5.1f}\"  G {float(r['phot_g_mean_mag']):6.3f}  BP-RP {bprp:5.2f}  plx {r['parallax'][:6]:>6}  ruwe {r['ruwe'][:5]:>5}  {r['phot_variable_flag']}")
ids = ",".join(r["source_id"] for r in rows)
eb = tap(f"SELECT source_id, frequency, 1/frequency AS period_d, global_ranking FROM gaiadr3.vari_eclipsing_binary WHERE source_id IN ({ids})")
print("\ngaiadr3.vari_eclipsing_binary rows among them:")
for r in eb:
    print(f"  {r['source_id']}  period {float(r['period_d']):.6f} d  global_ranking {float(r['global_ranking']):.3f}")

for r in eb:
    src = next(s for s in rows if s["source_id"] == r["source_id"])
    req = {"service": "Mast.Catalogs.Filtered.Tic.Position.Rows", "format": "json",
           "params": {"columns": "ID,ra,dec,Tmag,GAIA,Vmag,Teff,contratio", "filters": [], "ra": float(src["ra"]), "dec": float(src["dec"]), "radius": 10 / 3600}}
    body = urllib.parse.urlencode({"request": json.dumps(req)}).encode()
    d = json.loads(urllib.request.urlopen(urllib.request.Request("https://mast.stsci.edu/api/v0/invoke", data=body, headers=UA), timeout=120).read())
    print(f"\nTIC entries within 10 arcsec of Gaia DR3 {r['source_id']}:")
    for row in d.get("data", []):
        print(f"  TIC {row['ID']}  Tmag {row['Tmag']}  Vmag {row['Vmag']}  Teff {row['Teff']}  contratio {row['contratio']}  GAIA {row['GAIA']}")

q = urllib.parse.urlencode({"-source": "B/vsx/vsx", "-c": f"{RA} {DEC}", "-c.rs": "60", "-out": "OID,Name,Type,Period,max,min,Epoch,_r", "-out.max": "50"})
txt = urllib.request.urlopen(urllib.request.Request("https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?" + q, headers=UA), timeout=120).read().decode("utf-8", "replace")
print("\nVSX (VizieR B/vsx/vsx copy) within 60 arcsec:")
print("\n".join("  " + l for l in txt.splitlines() if l and not l.startswith("#")))
