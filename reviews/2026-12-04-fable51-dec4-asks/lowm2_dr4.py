"""Does Gaia DR4 keep the DR3 SB1 orbits of the fresh-band yield targets?

    python lowm2_dr4.py [--clone C:\\Home\\tmp\\eba-clone] > lowm2_dr4.txt

Reads the yield targets from inclination-prior.csv in the clone and their DR3 orbits from
the cohorts' population.json files, then asks ESA's logged-in TAP for every target's DR4
non-single-star solutions and DR4 radial-velocity time-series statistics. Writes
lowm2_dr4.csv (one row per target: DR3 P, K1, significance; DR4 solution types, the DR4
SB1-type P and K1 and significance where there is one; DR4 epoch count and RV range) and
prints the comparison by group: low-M2 unfound (M2 < 0.4 and giant or BP-RP > 1), other
unfound, found."""
import csv, glob, http.cookiejar, json, os, sys, urllib.parse, urllib.request
from statistics import median

a = sys.argv[1:]
CLONE = a[a.index("--clone") + 1] if "--clone" in a else r"C:\Home\tmp\eba-clone"
HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "house-fable51"}
TAP = "https://gea.esac.esa.int/tap-server/tap/sync"


def login():
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    sec = json.load(open(r"C:\Home\.secrets\gaia-archive.json"))
    body = urllib.parse.urlencode({"username": sec["username"], "password": sec["password"]}).encode()
    op.open(urllib.request.Request("https://gea.esac.esa.int/tap-server/login", data=body, headers=UA), timeout=60)
    return op


def query(op, q):
    body = urllib.parse.urlencode({"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}).encode()
    r = op.open(urllib.request.Request(TAP, data=body, headers=UA), timeout=900)
    return list(csv.DictReader(r.read().decode("utf-8").splitlines()))


def chunks(xs, n=500):
    for i in range(0, len(xs), n):
        yield xs[i:i + n]


# targets and their DR3 orbits
pop = {}
for f in sorted(glob.glob(os.path.join(CLONE, "reviews", "2026-11-05-*", "fresh-band*", "population.json"))):
    for tic, v in json.load(open(f))["targets"].items():
        pop[str(tic)] = v["gaia"]
rows = list(csv.DictReader(open(os.path.join(CLONE, "reviews", "duet-findings", "yield", "inclination-prior.csv"))))
for r in rows:
    g = pop[r["tic"]]
    r["source_id"] = g["source_id"]
    r["dr3_type"] = g["nss_solution_type"]
    r["dr3_P"] = float(g["period"]); r["dr3_P_err"] = float(g["period_error"] or 0)
    r["dr3_K1"] = float(g["semi_amplitude_primary"]); r["dr3_sig"] = float(g["significance"])
    low = float(r["M2"]) < 0.4 and (r["giant"] in ("True", "1") or float(r["bp_rp"]) > 1)
    found = r["found"] in ("True", "1")
    r["grp"] = "found" if found else ("lowM2_unfound" if low else "other_unfound")

op = login()
ids = [r["source_id"] for r in rows]
nss, rvs = {}, {}
for ch in chunks(ids):
    for n in query(op, "SELECT source_id, solution_type, period, period_error, eccentricity, semi_amplitude_primary, semi_amplitude_primary_error, significance, rv_n_good_obs_primary FROM gaiadr4.nss_two_body_orbit WHERE source_id IN (%s)" % ",".join(ch)):
        nss.setdefault(n["source_id"], []).append(n)
    for n in query(op, "SELECT source_id, num_selected_rv, time_duration_rv, range_rv, std_dev_rv FROM gaiadr4.vari_rad_vel_statistics WHERE source_id IN (%s)" % ",".join(ch)):
        rvs[n["source_id"]] = n

SB = ("SB1", "SB1C", "SB2", "SB2C", "AstroSpectroSB1", "AstroSpectroSB1C", "EclipsingSpectro", "EclipsingSpectroSB1", "EclipsingSpectroSB2")
out = ["tic", "source_id", "grp", "M1", "M2", "giant", "bp_rp", "dr3_type", "dr3_P", "dr3_K1", "dr3_sig",
       "dr4_types", "dr4_P", "dr4_P_err", "dr4_K1", "dr4_K1_err", "dr4_sig", "dr4_rv_n", "dr4_P_match", "rv_epochs", "rv_range", "rv_std"]
with open(os.path.join(HERE, "lowm2_dr4.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=out, extrasaction="ignore")
    w.writeheader()
    for r in rows:
        sols = nss.get(r["source_id"], [])
        r["dr4_types"] = "|".join(sorted(s["solution_type"] for s in sols))
        sb = [s for s in sols if s["solution_type"] in SB and s["semi_amplitude_primary"] not in ("", None)]
        if sb:
            s = max(sb, key=lambda s: float(s["significance"] or 0))
            r["dr4_P"] = float(s["period"]); r["dr4_P_err"] = float(s["period_error"] or 0)
            r["dr4_K1"] = float(s["semi_amplitude_primary"]); r["dr4_K1_err"] = float(s["semi_amplitude_primary_error"] or 0)
            r["dr4_sig"] = float(s["significance"] or 0); r["dr4_rv_n"] = s["rv_n_good_obs_primary"]
            r["dr4_P_match"] = abs(r["dr4_P"] - r["dr3_P"]) / max(1e-9, (r["dr3_P_err"] ** 2 + r["dr4_P_err"] ** 2) ** 0.5) < 5 or abs(r["dr4_P"] / r["dr3_P"] - 1) < 0.01
        v = rvs.get(r["source_id"])
        if v:
            r["rv_epochs"] = v["num_selected_rv"]; r["rv_range"] = v["range_rv"]; r["rv_std"] = v["std_dev_rv"]
        w.writerow(r)

print("DR4 against the DR3 SB1 orbits of the %d yield targets" % len(rows))
print("%-16s %5s %7s %7s %7s %7s %9s %9s %7s" % ("group", "n", "anyNSS", "SBsol", "Pmatch", "noSB", "medK4/K3", "K4/K3<.7", "rvN"))
for grp in ("lowM2_unfound", "other_unfound", "found"):
    g = [r for r in rows if r["grp"] == grp]
    anyn = sum(bool(r["dr4_types"]) for r in g)
    sb = [r for r in g if "dr4_K1" in r]
    pm = sum(bool(r.get("dr4_P_match")) for r in sb)
    ratios = [r["dr4_K1"] / r["dr3_K1"] for r in sb if r.get("dr4_P_match")]
    rvn = [int(r["rv_epochs"]) for r in g if r.get("rv_epochs")]
    print("%-16s %5d %7d %7d %7d %7d %9s %9d %7s" % (grp, len(g), anyn, len(sb), pm, len(g) - len(sb),
          ("%.3f" % median(ratios)) if ratios else "-", sum(x < 0.7 for x in ratios), ("%d" % median(rvn)) if rvn else "-"))
print()
print("By DR3 significance, unfound targets only: share with a DR4 SB-type solution whose period matches DR3")
for lo, hi in ((0, 15), (15, 30), (30, 1e9)):
    g = [r for r in rows if r["grp"] != "found" and lo <= r["dr3_sig"] < hi]
    sb = [r for r in g if r.get("dr4_P_match")]
    print("  sig %3d-%-4s  n %4d  DR4 SB with matching P %4d (%.2f)" % (lo, "%d" % hi if hi < 1e9 else "", len(g), len(sb), len(sb) / max(1, len(g))))
print()
print("Low-M2 unfound targets with no DR4 SB-type solution, by what DR4 says instead:")
from collections import Counter
c = Counter(r["dr4_types"] or "(no NSS row)" for r in rows if r["grp"] == "lowM2_unfound" and "dr4_K1" not in r)
for k, n in c.most_common():
    print("  %4d  %s" % (n, k))
