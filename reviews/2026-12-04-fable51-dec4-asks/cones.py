"""Catalogue cone searches for a list of Gaia DR3 sources.

    python cones.py ids.csv [--radius 60] > cones.txt

ids.csv is label,source_id. Coordinates come from gaiadr3.gaia_source (anonymous ESA TAP).
For each source: VSX (AAVSO API), SIMBAD (TAP, Harvard mirror), ASAS-SN variables (VizieR II/366, asu-tsv at the Harvard mirror),
the IJspeert et al. 2024 TESS eclipsing-binary list (VizieR J/A+A/691/A242) and Prsa et al. 2022 (J/ApJS/258/16) within the
radius, in arcseconds. Prints one block per source."""
import csv, json, sys, urllib.parse, urllib.request

a = sys.argv[1:]
IDS = a[0]
R = float(a[a.index("--radius") + 1]) if "--radius" in a else 60.0
UA = {"User-Agent": "house-fable51"}
ESA = "https://gea.esac.esa.int/tap-server/tap/sync"
SIMBAD = "https://simbad.cfa.harvard.edu/simbad/sim-tap/sync"
VIZIER = "https://vizier.cfa.harvard.edu/viz-bin/asu-tsv"
VSX = "https://www.aavso.org/vsx/index.php"


def tap(url, q, fmt="csv"):
    body = urllib.parse.urlencode({"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": fmt, "QUERY": q}).encode()
    r = urllib.request.urlopen(urllib.request.Request(url, data=body, headers=UA), timeout=180)
    return list(csv.DictReader(r.read().decode("utf-8", "replace").splitlines()))


def vsx(ra, dec, rad):
    u = VSX + "?" + urllib.parse.urlencode({"view": "api.list", "ra": ra, "dec": dec, "radius": rad / 3600.0, "format": "json"})
    r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120)
    d = json.loads(r.read().decode("utf-8", "replace"))
    v = d.get("VSXObjects", {}).get("VSXObject", [])
    return v if isinstance(v, list) else [v]


def vizier(src, ra, dec, rad, out):
    q = {"-source": src, "-c": "%.6f %+.6f" % (ra, dec), "-c.rs": rad, "-out.max": 10}
    if out:
        q["-out"] = out
    r = urllib.request.urlopen(urllib.request.Request(VIZIER + "?" + urllib.parse.urlencode(q), headers=UA), timeout=120)
    return [l for l in r.read().decode("utf-8", "replace").splitlines() if l.strip() and not l.startswith("#")]


ids = [(l.split(",")[0], l.split(",")[1].strip()) for l in open(IDS) if l.strip()]
rows = tap(ESA, "SELECT source_id, ra, dec, phot_g_mean_mag, bp_rp, phot_variable_flag FROM gaiadr3.gaia_source WHERE source_id IN (%s)"
           % ",".join(s for _, s in ids))
pos = {r["source_id"]: r for r in rows}

for lab, sid in ids:
    p = pos.get(sid)
    print("=" * 78)
    if not p:
        print(lab, sid, "NOT IN gaiadr3.gaia_source")
        continue
    ra, dec = float(p["ra"]), float(p["dec"])
    print("%s  Gaia DR3 %s  ra %.6f dec %+.6f  G %s  BP-RP %s  var flag %s" % (lab, sid, ra, dec, p["phot_g_mean_mag"], p["bp_rp"], p["phot_variable_flag"]))
    def cone(rc, dc):
        return "1=CONTAINS(POINT('ICRS', %s, %s), CIRCLE('ICRS', %.6f, %.6f, %.6f))" % (rc, dc, ra, dec, R / 3600)
    try:
        v = vsx(ra, dec, R)
        print("  VSX (%d within %.0f\"):" % (len(v), R))
        for o in v:
            print("    %s | %s | P %s | %s | %s %s | sep? ra %s dec %s" % (o.get("Name"), o.get("VariabilityType"), o.get("Period"),
                  o.get("Category"), o.get("MaxMag"), o.get("MinMag"), o.get("RA2000"), o.get("Declination2000")))
    except Exception as e:
        print("  VSX: ERROR", e)
    try:
        s = tap(SIMBAD, "SELECT main_id, otype, sp_type, DISTANCE(POINT('ICRS', ra, dec), POINT('ICRS', %.6f, %.6f))*3600 AS sep FROM basic WHERE %s"
                % (ra, dec, cone("ra", "dec")))
        print("  SIMBAD (%d):" % len(s))
        for o in s:
            print("    %s | otype %s | sp %s | sep %.1f\"" % (o["main_id"], o["otype"], o["sp_type"], float(o["sep"])))
    except Exception as e:
        print("  SIMBAD: ERROR", e)
    for name, src, out in (("ASAS-SN II/366", "II/366", ""),
                           ("IJspeert 2024 J/A+A/691/A242", "J/A+A/691/A242", ""),
                           ("Prsa 2022 TESS EBs J/ApJS/258/16", "J/ApJS/258/16", "")):
        try:
            print("  %s:" % name)
            for line in vizier(src, ra, dec, R, out):
                print("    " + line)
        except Exception as e:
            print("  %s: ERROR %s" % (name, e))
