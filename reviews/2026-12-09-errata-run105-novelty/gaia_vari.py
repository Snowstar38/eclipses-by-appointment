r"""What Gaia DR4's variability pipeline says about each source.

    python gaia_vari.py ids.csv > gaia-vari.txt

Prints the vari_summary membership flags (which variability tables hold the
source), the G-band amplitude statistics, and every non-trivial class
probability from the Ovr classifier. The eclipsing-binary classes are
ECL, EA_EB, EW and ELL; prob_ecl is the parent class.
"""
import csv, http.cookiejar, json, sys, urllib.parse, urllib.request

UA = {"User-Agent": "house-novelty-check"}
TAP = "https://gea.esac.esa.int/tap-server/tap/sync"
ids = [(l.split(",")[0], l.split(",")[1].strip()) for l in open(sys.argv[1]) if l.strip()]
lab = {s: l for l, s in ids}
IN = ",".join(s for _, s in ids)
cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
sec = json.load(open(r"C:\Home\.secrets\gaia-archive.json"))
op.open(urllib.request.Request("https://gea.esac.esa.int/tap-server/login",
        data=urllib.parse.urlencode({"username": sec["username"], "password": sec["password"]}).encode(),
        headers=UA), timeout=60)


def query(q):
    body = urllib.parse.urlencode({"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}).encode()
    return list(csv.DictReader(op.open(urllib.request.Request(TAP, data=body, headers=UA), timeout=600).read().decode().splitlines()))


print("== gaiadr4.vari_summary: which variability tables hold the source")
cols = ("source_id, in_vari_eclipsing_binary, in_vari_classifier_result, in_vari_short_timescale, "
        "in_vari_long_period_variable, in_vari_rotation_modulation, in_vari_planetary_transit, "
        "in_vari_compact_companion, in_vari_unsupervised, num_selected_g_fov, range_mag_g_fov, "
        "std_dev_mag_g_fov, mean_mag_g_fov, time_duration_g_fov")
for r in query("SELECT %s FROM gaiadr4.vari_summary WHERE source_id IN (%s)" % (cols, IN)):
    print("  [%s] %s" % (lab.get(r["source_id"], "?"), {k: v for k, v in r.items() if v not in ("", None)}))

print("\n== gaiadr4.vari_classifier_result: every class probability above 0.005")
for r in query("SELECT * FROM gaiadr4.vari_classifier_result WHERE source_id IN (%s)" % IN):
    probs = {}
    for k, v in r.items():
        if k.startswith("prob_") and v not in ("", None):
            try:
                f = float(v)
            except ValueError:
                continue
            if f > 0.005:
                probs[k[5:]] = round(f, 4)
    print("  [%s] best=%r prob=%r used_in_training=%s" % (
        lab.get(r["source_id"], "?"), r.get("classifier_best_class_name"),
        r.get("classifier_best_class_prob"), r.get("used_in_training")))
    print("      %s" % dict(sorted(probs.items(), key=lambda kv: -kv[1])))
