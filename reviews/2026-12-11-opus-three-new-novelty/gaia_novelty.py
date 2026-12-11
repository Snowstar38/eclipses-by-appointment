"""Gaia-side novelty and inclinations for the faint-giant eclipsers.

The source_id column of reviews/duet-findings/faint-giants/giant-eclipsers.csv is a
DR4 identifier (the sample comes from a DR4 spectroscopic-orbit export), so a DR3
table keyed on it answers nothing. Every DR3 question here is asked on the DR3
identifier that gaiadr4.dr3_neighbourhood gives for each source.

Asks:
  gaiadr4.vari_eclipsing_binary / gaiadr3.vari_eclipsing_binary  -- has Gaia itself
    published these as eclipsing binaries?
  gaiadr4.vari_classifier_result / gaiadr3.vari_classifier_result -- any variability class.
  gaiadr4.vari_summary on the DR4 ids -- is the source in the variability processing at all.
  gaiadr4.nss_two_body_orbit, every solution a source has -- inclination where a
    solution type carries one (AstroSpectroSB1, Orbital, EclipsingSpectroSB1).

Writes gaia-novelty.csv (one row per source) and gaia-inclinations.csv (every DR4
solution with an inclination, for the eclipsers and for the 38 AstroSpectroSB1
targets that were searched).

    python gaia_novelty.py          (from the repository root)
"""
import csv, http.cookiejar, json, sys, urllib.parse, urllib.request

UA = {"User-Agent": "house-opus"}
TAP = "https://gea.esac.esa.int/tap-server/tap/sync"
HERE = "reviews/2026-12-11-opus-three-new-novelty/"
FG = "reviews/2026-12-11-opus-three-new-novelty/"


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


def main():
    ecl = list(csv.DictReader(open(FG + "three-new.csv", encoding="utf-8")))
    tgt = list(csv.DictReader(open("reviews/duet-findings/faint-giants/giant-targets.csv", encoding="utf-8")))
    astro = [t["source_id"] for t in tgt if t["solution_type"] == "AstroSpectroSB1"]
    dr4 = [e["source_id"] for e in ecl]
    print("%d eclipsers, %d AstroSpectroSB1 targets" % (len(dr4), len(astro)))

    op = login()
    IN = ",".join(dr4)

    nb = query(op, "SELECT dr3_source_id, source_id, angular_distance, magnitude_difference, probable_match "
                   "FROM gaiadr4.dr3_neighbourhood WHERE source_id IN (%s)" % IN)
    # closest DR3 neighbour per DR4 source, and how many candidates it had
    d3 = {}
    for r in nb:
        k = r["source_id"]
        if r["probable_match"].lower() not in ("true", "t", "1"):
            continue
        d = float(r["angular_distance"])
        if k not in d3 or d < d3[k][1]:
            d3[k] = (r["dr3_source_id"], d, 0)
    for r in nb:
        k = r["source_id"]
        if k in d3:
            d3[k] = (d3[k][0], d3[k][1], d3[k][2] + 1)
    print("dr3_neighbourhood: %d rows, %d of %d sources resolved" % (len(nb), len(d3), len(dr4)))
    same = sum(1 for k, v in d3.items() if k == v[0])
    print("  DR3 id identical to DR4 id: %d; renumbered: %d" % (same, len(d3) - same))

    IN3 = ",".join(v[0] for v in d3.values()) or "0"

    eb4 = {r["source_id"]: r for r in query(op, "SELECT source_id, frequency, model_type FROM gaiadr4.vari_eclipsing_binary WHERE source_id IN (%s)" % IN)}
    eb3 = {r["source_id"]: r for r in query(op, "SELECT source_id, frequency, model_type FROM gaiadr3.vari_eclipsing_binary WHERE source_id IN (%s)" % IN3)}
    print("vari_eclipsing_binary: DR4 %d, DR3 %d" % (len(eb4), len(eb3)))

    cl4 = {}
    for r in query(op, "SELECT source_id, classifier_name, classifier_best_class_name, classifier_best_class_prob FROM gaiadr4.vari_classifier_result WHERE source_id IN (%s)" % IN):
        cl4.setdefault(r["source_id"], []).append("%s=%s(%.2f)" % (r["classifier_name"], r["classifier_best_class_name"], float(r["classifier_best_class_prob"] or 0)))
    cl3 = {}
    for r in query(op, "SELECT source_id, classifier_name, best_class_name, best_class_score FROM gaiadr3.vari_classifier_result WHERE source_id IN (%s)" % IN3):
        cl3.setdefault(r["source_id"], []).append("%s=%s(%.2f)" % (r["classifier_name"], r["best_class_name"], float(r["best_class_score"] or 0)))
    print("vari_classifier_result: DR4 %d, DR3 %d" % (len(cl4), len(cl3)))

    try:
        vs4 = {r["source_id"] for r in query(op, "SELECT source_id FROM gaiadr4.vari_summary WHERE source_id IN (%s)" % IN)}
    except Exception as e:
        print("vari_summary: ERROR", e)
        vs4 = set()
    print("vari_summary DR4: %d of %d" % (len(vs4), len(dr4)))

    sols = {}
    for r in query(op, "SELECT * FROM gaiadr4.nss_two_body_orbit WHERE source_id IN (%s)" % ",".join(dr4 + astro)):
        sols.setdefault(r["source_id"], []).append(r)
    print("nss_two_body_orbit: %d sources, %d solutions" % (len(sols), sum(len(v) for v in sols.values())))

    with open(HERE + "gaia-novelty.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source_id", "dr3_source_id", "dr3_sep_mas", "dr3_candidates", "dr4_vari_eb",
                    "dr3_vari_eb", "dr4_vari_eb_period_d", "dr3_vari_eb_period_d",
                    "dr4_classes", "dr3_classes", "in_dr4_vari_summary", "dr4_solution_types"])
        for e in ecl:
            s = e["source_id"]
            i3, sep, n3 = d3.get(s, ("", "", 0))
            def per(d):
                return "%.6f" % (1 / float(d["frequency"])) if d and d.get("frequency") else ""
            w.writerow([s, i3, "%.1f" % (sep * 1000) if sep != "" else "", n3,
                        "yes" if s in eb4 else "no", "yes" if i3 in eb3 else "no",
                        per(eb4.get(s)), per(eb3.get(i3)),
                        ";".join(cl4.get(s, [])), ";".join(cl3.get(i3, [])),
                        "yes" if s in vs4 else "no",
                        ";".join(r["solution_type"] for r in sols.get(s, []))])

    with open(HERE + "gaia-inclinations.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source_id", "set", "solution_type", "period", "inclination", "inclination_error",
                    "eccentricity", "significance", "goodness_of_fit"])
        for s, rows in sorted(sols.items()):
            which = "eclipser" if s in set(dr4) else "astrospectro_target"
            for r in rows:
                w.writerow([s, which, r.get("solution_type", ""), r.get("period", ""),
                            r.get("inclination", ""), r.get("inclination_error", ""),
                            r.get("eccentricity", ""), r.get("significance", ""),
                            r.get("goodness_of_fit", "")])

    inc = [r for rows in sols.values() for r in rows if (r.get("inclination") or "").strip()]
    print("solutions carrying an inclination: %d" % len(inc))
    print("  of the 48 eclipsers: %d" % len([r for r in inc if r["source_id"] in set(dr4)]))


main()
