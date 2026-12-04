"""Gaia DR3 and DR4 archive rows for a list of sources, through ESA's logged-in TAP.

    python gaia_tap.py ids.csv > gaia_tap.txt

ids.csv is label,source_id. For each table below, prints the rows whose source_id is in the
list: DR3 and DR4 variability classifier results, DR3 eclipsing-binary rows, DR4 gaia_source
radial-velocity summary columns, DR4 non-single-star orbits of every solution type, and the
DR4 radial-velocity time-series statistics. The archive login is read from
C:\\Home\\.secrets\\gaia-archive.json."""
import csv, http.cookiejar, json, sys, urllib.parse, urllib.request

UA = {"User-Agent": "house-fable51"}
TAP = "https://gea.esac.esa.int/tap-server/tap/sync"
ids = [(l.split(",")[0], l.split(",")[1].strip()) for l in open(sys.argv[1]) if l.strip()]
lab = {s: l for l, s in ids}
IN = ",".join(s for _, s in ids)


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


QUERIES = [
    ("gaiadr3.vari_classifier_result", "SELECT source_id, classifier_name, best_class_name, best_class_score FROM gaiadr3.vari_classifier_result WHERE source_id IN (%s)"),
    ("gaiadr4.vari_classifier_result", "SELECT source_id, classifier_name, classifier_best_class_name, classifier_best_class_prob FROM gaiadr4.vari_classifier_result WHERE source_id IN (%s)"),
    ("gaiadr3.vari_eclipsing_binary", "SELECT source_id, frequency, model_type, num_model_parameters FROM gaiadr3.vari_eclipsing_binary WHERE source_id IN (%s)"),
    ("gaiadr3.nss_two_body_orbit", "SELECT * FROM gaiadr3.nss_two_body_orbit WHERE source_id IN (%s)"),
    ("gaiadr4.nss_two_body_orbit", "SELECT * FROM gaiadr4.nss_two_body_orbit WHERE source_id IN (%s)"),
    ("gaiadr4.gaia_source", "SELECT * FROM gaiadr4.gaia_source WHERE source_id IN (%s)"),
    ("gaiadr4.vari_rad_vel_statistics", "SELECT * FROM gaiadr4.vari_rad_vel_statistics WHERE source_id IN (%s)"),
    ("gaiadr4.vari_eclipsing_binary", "SELECT source_id, frequency, model_type, num_model_parameters FROM gaiadr4.vari_eclipsing_binary WHERE source_id IN (%s)"),
]

KEEP = ("source_id", "solution_type", "nss_solution_type", "period", "eccentricity", "arg_periastron", "t_periastron", "semi_amplitude",
        "center_of_mass", "significance", "goodness_of_fit", "mass_function", "mass_ratio", "flags", "inclination", "phot_g_mean_mag", "bp_rp",
        "ruwe", "parallax", "radial_velocity", "rv_", "phot_variable_flag", "non_single_star", "teff_gspphot", "classprob", "efficiency", "obj_func", "a_thiele", "b_thiele", "f_thiele", "g_thiele", "c_thiele", "h_thiele", "semi_major", "a0", "astrometric", "rv_used")

op = login()
for name, q in QUERIES:
    print("=" * 78)
    print(name)
    try:
        rows = query(op, q % IN)
    except Exception as e:
        print("  ERROR", e)
        continue
    print("  %d rows" % len(rows))
    for r in rows:
        keep = {k: v for k, v in r.items() if v not in ("", None) and (len(r) < 40 or any(k.startswith(p) for p in KEEP))}
        print("  [%s]" % lab.get(r.get("source_id", ""), "?"), keep)
