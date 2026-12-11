"""SIMBAD identifier, object type and reference count for each faint-giant eclipser.

A cone of 3" per target. The object type is the broadest statement of what the literature
already calls each star, and nbref is how often it has been mentioned at all: a star with
nbref 0 and otype '*' has never been written about as anything but a catalogue row.
The CDS host answers 404 from this machine, so the Harvard mirror is used. Writes simbad.csv.

    python simbad.py          (from the repository root)
"""
import concurrent.futures as cf, csv, urllib.parse, urllib.request

TAP = "https://simbad.cfa.harvard.edu/simbad/sim-tap/sync"
HERE = "reviews/2026-12-11-opus-three-new-novelty/"
FG = "reviews/2026-12-11-opus-three-new-novelty/"


def q(adql):
    body = urllib.parse.urlencode({"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": adql}).encode()
    r = urllib.request.urlopen(urllib.request.Request(
        TAP, data=body, headers={"User-Agent": "house-opus"}), timeout=180)
    return list(csv.DictReader(r.read().decode("utf-8").splitlines()))


def one(e):
    ra, dec = float(e["ra"]), float(e["dec"])
    adql = ("SELECT main_id, otype_txt, nbref, "
            "DISTANCE(POINT('ICRS', ra, dec), POINT('ICRS', %.7f, %.7f)) * 3600 AS sep "
            "FROM basic WHERE 1 = CONTAINS(POINT('ICRS', ra, dec), "
            "CIRCLE('ICRS', %.7f, %.7f, 3./3600.)) ORDER BY sep" % (ra, dec, ra, dec))
    try:
        rows = q(adql)
    except Exception as ex:
        return e["source_id"], None, repr(ex)[:80]
    return e["source_id"], rows[0] if rows else None, ""


ecl = list(csv.DictReader(open(FG + "three-new.csv", encoding="utf-8")))
with cf.ThreadPoolExecutor(5) as ex:
    res = {s: (r, err) for s, r, err in ex.map(one, ecl)}
with open(HERE + "simbad.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["source_id", "main_id", "otype", "nbref", "sep_arcsec", "error"])
    for e in ecl:
        r, err = res[e["source_id"]]
        w.writerow([e["source_id"], r["main_id"] if r else "", r["otype_txt"] if r else "",
                    r["nbref"] if r else "", "%.2f" % float(r["sep"]) if r else "", err])
ok = sum(1 for r, err in res.values() if r)
bad = [s for s, (r, err) in res.items() if err]
print("%d of %d matched within 3\"%s" % (ok, len(ecl), ("; %d error(s): %s" % (len(bad), bad)) if bad else ""))
from collections import Counter
print(Counter(r["otype_txt"] for r, _ in res.values() if r).most_common())
print("nbref 0:", sum(1 for r, _ in res.values() if r and r["nbref"] == "0"))
