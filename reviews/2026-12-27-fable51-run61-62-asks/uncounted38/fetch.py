"""Query every catalogue for the 38 stars and cache the answers under raw/.

    python fetch.py            VizieR and Gaia
    python fetch.py simbad     SIMBAD only
    python fetch.py atlas wise   those VizieR catalogues only

Reads the README table (TIC, G, period, depth, other eclipses) and uncounted-stars.csv (positions, Gaia DR4 ids). Writes
stars.csv and one JSON per service in raw/. VizieR cones are 60 arcsec; an answer counts only if it carries the catalogue's own header.
Each VizieR catalogue is also asked for one object known to be in it, with the same function and radius."""
import csv, io, json, math, os, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

D = "C:/Home/tmp/eba-clone/reviews/duet-findings/spherex/"
UA = {"User-Agent": "catalogue-screen"}
ESA = "https://gea.esac.esa.int/tap-server/tap/sync"
SIMBAD = "https://simbad.cfa.harvard.edu/simbad/sim-tap/sync"
VIZIER = "https://vizier.cfa.harvard.edu/viz-bin/asu-tsv"
R = 60
CATS = {"vsx": "B/vsx/vsx", "asassn": "II/366", "ztf": "J/ApJS/249/18", "ijspeert": "J/A+A/691/A242", "prsa": "J/ApJS/258/16", "kostov": "J/ApJS/279/50",
        "atlas": "J/AJ/156/241", "wise": "J/ApJS/237/28"}
CONTROL = {"vsx": (299.89905, 39.99150), "asassn": (299.64036, 40.04896), "ztf": (297.40364, 40.05199), "ijspeert": (298.52875, 39.74614),
           "prsa": (298.15008, 40.65626), "kostov": (298.46520, 38.82148), "atlas": (300.07737, 39.17094)}


def get(url, data=None, tries=6, timeout=150):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, data=data, headers=UA), timeout=timeout).read().decode("utf-8", "replace")
        except Exception as e:
            err = "%s %s" % (type(e).__name__, e)
            time.sleep(5 * (i + 1))
    raise RuntimeError(err)


def tap(url, q, **k):
    t = get(url, urllib.parse.urlencode({"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}).encode(), **k)
    if t.lstrip().startswith("<"):
        raise RuntimeError(re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", t))[:300])
    return list(csv.DictReader(io.StringIO(t)))


def sep(ra, dec, a, d):
    x = (a - ra + 180) % 360 - 180
    return 3600 * math.hypot(x * math.cos(math.radians(dec)), d - dec)


def cone(src, ra, dec, R=R):
    t = get(VIZIER + "?" + urllib.parse.urlencode({"-source": src, "-c": "%.6f %+.6f" % (ra, dec), "-c.rs": R, "-out.max": 50}))
    if "#Name: " + src.replace("/vsx/vsx", "/vsx") not in t or "service_protocol" not in t:
        raise RuntimeError("not a catalogue answer: " + t[-200:])
    out, table, head, n = [], None, None, 0
    for l in t.splitlines():
        if l.startswith("#Name:"):
            table = l.split(":", 1)[1].strip()
        if l.startswith("#"):
            if l.startswith("#INFO") and "rror" in l:
                raise RuntimeError(l)
            continue
        if not l.strip():
            head = None; continue
        f = [x.strip() for x in l.split("\t")]
        if head is None:
            head, n = f, 0; continue
        n += 1
        if n <= 2:
            continue
        r = dict(zip(head, f)); r["_table"] = table; r["_sep"] = round(sep(ra, dec, float(r["RAJ2000"]), float(r["DEJ2000"])), 2); out.append(r)
    return sorted(out, key=lambda r: r["_sep"])


def attempt(f, *a):
    try:
        return {"ok": True, "rows": f(*a)}
    except Exception as e:
        return {"ok": False, "error": str(e)[:400]}


only = sys.argv[1:]
T = []
for l in open(D + "README.md", encoding="utf-8"):
    m = re.match(r"\s*\| (\d+) \| ([\d.]+) \| ([\d.]+) ± ([\d.]+) \| ([\d.]+) \| (\d+) \| (\d+)( \+ TESS)? \| ([^|]+) \|", l)
    if m:
        T.append(dict(tic=m[1], G=m[2], P=m[3], P_err=m[4], gaia_P=m[5], depth_ppt=m[6], n_other=m[7], tess="1" if m[8] else "", seen_by=m[9].strip()))
assert len(T) == 38, len(T)
J = {r["row_id"]: r for r in csv.DictReader(open(D + "uncounted-judged.csv"))}
assert {k for k, r in J.items() if r["repeats"] == "True"} == {"T" + t["tic"] for t in T}
S = {r["tic"]: r for r in csv.DictReader(open(D + "uncounted-stars.csv"))}
SECOND = {"138724760", "364125814"}
for t in T:
    s, j = S[t["tic"]], J["T" + t["tic"]]
    assert abs(float(j["P"]) - float(t["P"])) < 0.02 and abs(int(float(j["others"])) - int(t["n_other"])) == 0, t
    t["gaia_dr4"] = s["gaia_dr4"]
    dt = -16.0 / 3.6e6
    t["dec"] = float(s["dec"]) + float(s["pmdec"] or 0) * dt
    t["ra"] = float(s["ra"]) + float(s["pmra"] or 0) * dt / math.cos(math.radians(float(s["dec"])))
    t["ra_g"], t["dec_g"] = s["ra"], s["dec"]
    t["two"] = t["n_other"] == "2" and not t["tess"] and t["tic"] not in SECOND
print("two-eclipse stars:", sum(t["two"] for t in T))

save = lambda n, o: json.dump(o, open("raw/%s.json" % n, "w"), indent=1)
def simbad(t):
    q = ("SELECT main_id, otype, sp_type, ra, dec FROM basic WHERE 1=CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', %.7f, %.7f, %.6f))" % (t["ra"], t["dec"], R / 3600))
    o = tap(SIMBAD, q, tries=2, timeout=40)
    for r in o:
        r["_sep"] = round(sep(t["ra"], t["dec"], float(r["ra"]), float(r["dec"])), 2)
    return sorted(o, key=lambda r: r["_sep"])


if sys.argv[1:] == ["simbad"]:
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(lambda t: attempt(simbad, t), T))
        save("simbad", {t["tic"]: r for t, r in zip(T, res)})
        print("simbad    ok %d, with rows %d" % (sum(r["ok"] for r in res), sum(bool(r.get("rows")) for r in res)))
    sys.exit()

with ThreadPoolExecutor(8) as ex:
    for k, src in CATS.items():
        if only and k not in only:
            continue
        c = attempt(cone, src, *CONTROL.get(k, (300.0, 40.0)), R if k in CONTROL else 7200)
        print("%-9s control: %s" % (k, "%d rows, nearest %.2f\"" % (len(c["rows"]), c["rows"][0]["_sep"]) if c["ok"] and c["rows"] else c))
        res = list(ex.map(lambda t: attempt(cone, src, t["ra"], t["dec"]), T))
        save(k, {t["tic"]: r for t, r in zip(T, res)})
        print("%-9s stars: ok %d, with rows %d" % (k, sum(r["ok"] for r in res), sum(bool(r.get("rows")) for r in res)), flush=True)

if only:
    sys.exit()

IN = ",".join(t["gaia_dr4"] for t in T)
Q = {"dr3_source": "SELECT source_id, ra, dec, phot_g_mean_mag, phot_variable_flag, non_single_star FROM gaiadr3.gaia_source WHERE source_id IN (%s)" % IN,
     "dr4_to_dr3": "SELECT * FROM gaiadr4.dr3_neighbourhood WHERE dr4_source_id IN (%s)" % IN,
     "dr3_class": "SELECT source_id, classifier_name, best_class_name, best_class_score FROM gaiadr3.vari_classifier_result WHERE source_id IN (%s)" % IN,
     "dr3_eb": "SELECT source_id, frequency, model_type FROM gaiadr3.vari_eclipsing_binary WHERE source_id IN (%s)" % IN,
     "dr3_nss": "SELECT source_id, nss_solution_type, period, period_error, eccentricity FROM gaiadr3.nss_two_body_orbit WHERE source_id IN (%s)" % IN,
     "dr4_class": "SELECT source_id, classifier_name, classifier_best_class_name, classifier_best_class_prob FROM gaiadr4.vari_classifier_result WHERE source_id IN (%s)" % IN,
     "dr4_eb": "SELECT source_id, frequency, model_type FROM gaiadr4.vari_eclipsing_binary WHERE source_id IN (%s)" % IN}
for k, q in Q.items():
    r = attempt(tap, ESA, q); save(k, r)
    print("%-10s %s" % (k, len(r["rows"]) if r["ok"] else r["error"][:200]), flush=True)
with open("stars.csv", "w", newline="") as f:
    w = csv.DictWriter(f, list(T[0])); w.writeheader(); w.writerows(T)
