r"""Column names of the Gaia archive tables this check queries.

    python schema.py <table> [<table> ...]
"""
import csv, http.cookiejar, json, sys, urllib.parse, urllib.request
UA = {"User-Agent": "house-novelty-check"}
TAP = "https://gea.esac.esa.int/tap-server/tap/sync"
cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
sec = json.load(open(r"C:\Home\.secrets\gaia-archive.json"))
op.open(urllib.request.Request("https://gea.esac.esa.int/tap-server/login",
        data=urllib.parse.urlencode({"username": sec["username"], "password": sec["password"]}).encode(),
        headers=UA), timeout=60)
for t in sys.argv[1:]:
    q = ("SELECT column_name, datatype FROM tap_schema.columns WHERE table_name = '%s' ORDER BY column_name" % t)
    body = urllib.parse.urlencode({"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}).encode()
    rows = list(csv.DictReader(op.open(urllib.request.Request(TAP, data=body, headers=UA), timeout=300).read().decode().splitlines()))
    print("==", t, len(rows), "columns")
    print("  " + ", ".join(r["column_name"] for r in rows))
