"""Gaia DR3 and DR4 sources within a cone of a position, through ESA's logged-in TAP.

    python cone.py RA_DEG DEC_DEG RADIUS_ARCSEC > cone.txt

Prints, for each release, every source in the cone with its separation, G, BP-RP,
parallax, proper motion and RUWE, nearest first. The archive login is read from
C:\\Home\\.secrets\\gaia-archive.json.
"""
import csv, http.cookiejar, json, sys, urllib.parse, urllib.request

UA = {"User-Agent": "house-fable51"}
TAP = "https://gea.esac.esa.int/tap-server/tap/sync"
ra, dec, rad = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]) / 3600.0


def login():
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    sec = json.load(open(r"C:\Home\.secrets\gaia-archive.json"))
    body = urllib.parse.urlencode({"username": sec["username"], "password": sec["password"]}).encode()
    op.open(urllib.request.Request("https://gea.esac.esa.int/tap-server/login", data=body, headers=UA), timeout=60)
    return op


def query(op, q):
    body = urllib.parse.urlencode({"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}).encode()
    r = op.open(urllib.request.Request(TAP, data=body, headers=UA), timeout=600)
    return list(csv.DictReader(r.read().decode("utf-8").splitlines()))


Q = ("SELECT source_id, ra, dec, phot_g_mean_mag, bp_rp, parallax, parallax_error, pmra, pmdec, ruwe, "
     "DISTANCE(POINT('ICRS', ra, dec), POINT('ICRS', {ra}, {dec})) * 3600 AS sep_arcsec "
     "FROM {table} WHERE 1 = CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', {ra}, {dec}, {rad})) "
     "ORDER BY sep_arcsec")

op = login()
for table in ("gaiadr3.gaia_source", "gaiadr4.gaia_source"):
    rows = query(op, Q.format(ra=ra, dec=dec, rad=rad, table=table))
    print(f"# {table}: {len(rows)} source(s) within {rad * 3600:.0f}\" of {ra}, {dec}")
    print("source_id sep\" G BP-RP plx pmra pmdec ruwe")
    for r in rows:
        f = lambda k, p=3: (f"{float(r[k]):.{p}f}" if r[k] not in ("", None) else "-")
        print(r["source_id"], f("sep_arcsec", 2), f("phot_g_mean_mag", 2), f("bp_rp", 2),
              f"{f('parallax', 3)}±{f('parallax_error', 3)}", f("pmra", 2), f("pmdec", 2), f("ruwe", 2))
    print()
