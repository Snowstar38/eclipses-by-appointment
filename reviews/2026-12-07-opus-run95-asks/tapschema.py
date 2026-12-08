"""List archive tables whose name matches a substring.

    python tapschema.py neighbourhood
"""
import csv, http.cookiejar, json, re, sys, urllib.error, urllib.parse, urllib.request

UA = {"User-Agent": "house-opus"}
TAP = "https://gea.esac.esa.int/tap-server/tap/sync"


def login():
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    sec = json.load(open(r"C:\Home\.secrets\gaia-archive.json"))
    body = urllib.parse.urlencode(
        {"username": sec["username"], "password": sec["password"]}).encode()
    op.open(urllib.request.Request(
        "https://gea.esac.esa.int/tap-server/login", data=body, headers=UA), timeout=60)
    return op


def query(op, q):
    """Run one ADQL query. On an HTTP error, raise with the server's own message attached."""
    body = urllib.parse.urlencode(
        {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}).encode()
    try:
        r = op.open(urllib.request.Request(TAP, data=body, headers=UA), timeout=900)
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")
        detail = re.sub(r"<[^>]+>", " ", detail)
        detail = " ".join(detail.split())[:400]
        raise RuntimeError("TAP %s: %s" % (e.code, detail)) from None
    return list(csv.DictReader(r.read().decode("utf-8").splitlines()))


if __name__ == "__main__":
    op = login()
    pat = sys.argv[1] if len(sys.argv) > 1 else ""
    rows = query(op, "SELECT table_name FROM tap_schema.tables "
                     "WHERE table_name LIKE '%%%s%%' ORDER BY table_name" % pat)
    for r in rows:
        print(r["table_name"])
    print("%d table(s)" % len(rows))
