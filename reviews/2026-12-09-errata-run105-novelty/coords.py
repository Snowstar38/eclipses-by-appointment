r"""DR3 positions and photometry for the sources in ids.csv.

    python coords.py ids.csv
"""
import csv, http.cookiejar, json, sys, urllib.parse, urllib.request
UA = {"User-Agent": "house-novelty-check"}
TAP = "https://gea.esac.esa.int/tap-server/tap/sync"
ids = [(l.split(",")[0], l.split(",")[1].strip()) for l in open(sys.argv[1]) if l.strip()]
lab = {s: l for l, s in ids}
cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
sec = json.load(open(r"C:\Home\.secrets\gaia-archive.json"))
op.open(urllib.request.Request("https://gea.esac.esa.int/tap-server/login",
        data=urllib.parse.urlencode({"username": sec["username"], "password": sec["password"]}).encode(),
        headers=UA), timeout=60)
q = ("SELECT source_id, ra, dec, parallax, pmra, pmdec, ruwe, phot_g_mean_mag, bp_rp, "
     "teff_gspphot, logg_gspphot, phot_variable_flag, non_single_star "
     "FROM gaiadr3.gaia_source WHERE source_id IN (%s)" % ",".join(s for _, s in ids))
body = urllib.parse.urlencode({"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}).encode()
for r in csv.DictReader(op.open(urllib.request.Request(TAP, data=body, headers=UA), timeout=300).read().decode().splitlines()):
    print(lab.get(r["source_id"], "?"), {k: v for k, v in r.items() if v not in ("", None)})
