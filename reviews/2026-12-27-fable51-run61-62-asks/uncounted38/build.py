"""Join raw/ into uncounted38_screen.csv and print the counts.

    python build.py

A catalogue row is on the star within 5 arcsec; farther rows (to 60 arcsec) are neighbours, marked `nb` in the type cell.
`-` is asked and nothing there, `?` is not asked or not answered. `verdict` uses the requested catalogues only. `verdict_wide`
adds the Gaia DR4 classifier and the AF50w new-variable list (Zenodo 19057921 and 25313322). A star in a sample or an
unvetted list (Kostov 2025 table 2, the IJspeert 2024 search sample, ATLAS class `dubious`) has no claim from it."""
import csv, json, glob
from collections import Counter

L = lambda n: json.load(open("raw/%s.json" % n))
S = list(csv.DictReader(open("stars.csv")))
C = {k: L(k) for k in ("vsx", "asassn", "ztf", "ijspeert", "prsa", "kostov", "atlas", "wise")}
try:
    SIM = L("simbad")
except OSError:
    SIM = {}
CACHE = json.load(open("C:/Home/sky/data/opus56-edge-on/simbad.json"))
G = {}
for k in ("dr3_class", "dr3_eb", "dr3_nss", "dr4_class", "dr4_eb"):
    j = L(k); assert j["ok"], k
    G[k] = {r["source_id"]: r for r in j["rows"]}
AF = {}
for f in glob.glob("C:/Home/sky/data/opus56-long-appointments/zenodo/*/NewVar_AF50w_R*.csv"):
    for l in open(f, encoding="utf-8", errors="replace"):
        p = [x.strip() for x in l.split(",")]
        if len(p) > 11 and not l.startswith("#"):
            AF[p[2]] = p[11]
DEC = {}
for f in glob.glob("C:/Home/tmp/eba-clone/reviews/2026-12-2*/decisions.csv"):
    for r in csv.DictReader(open(f, encoding="utf-8")):
        if "earlier_flags" in r:
            DEC.setdefault(r["tic"], r["earlier_flags"])
EB = lambda t: t.upper().split(":")[0].split("|")[0] in ("E", "EA", "EB", "EW", "EC", "ED", "ECL", "ESD")


def agree(P, p):
    for n, f in (("P", 1), ("P/2", .5), ("2P", 2)):
        if abs(p / (P * f) - 1) < .01:
            return n


def hit(cat, tic, name, typ, per):
    a = C[cat][tic]
    if not a["ok"]:
        return ["?"] * 4, None
    if not a["rows"]:
        return ["-"] * 4, None
    r = a["rows"][0]; on = r["_sep"] <= 5
    p = next((r[c] for c in per if r.get(c)), "")
    t = r.get(typ) or "suspected"
    return [r[name], t if on else "nb " + t, p.rstrip("0").rstrip(".") if "." in p and "e" not in p else p, r["_sep"]], (on, t, float(p) if p else None)


out = []
for s in S:
    t, g, P = s["tic"], s["gaia_dr4"], float(s["P"])
    o = dict(tic=t, gaia_dr3=g, ra="%.6f" % float(s["ra"]), dec="%.6f" % float(s["dec"]), G=s["G"], duet_P=s["P"], n_other_eclipses=s["n_other"] + ("+TESS" if s["tess"] else ""), rests_on_two=s["two"])
    H = []
    for cat, a in (("vsx", ("Name", "Type", ["Period"])), ("asassn", ("ASASSN-V", "Type", ["Per"])), ("ztf", ("ID", "Type", ["Per", "Per-g", "Per-r"]))):
        c, h = hit(cat, t, *a); H.append(h) if h else 0
        o.update(zip([cat + x for x in ("_name", "_type", "_P", "_sep")], c))
    own = lambda c: [r for r in C[c][t].get("rows", []) if r.get("TIC", "").lstrip("0") == t or r["_sep"] <= 5]
    tab = lambda c: {r["_table"].split("/")[-1] for r in own(c)}
    x = tab("ijspeert"); o["ijspeert"] = "?" if not C["ijspeert"][t]["ok"] else "EB list" if "obaf-eb1" in x else "search sample only" if x else "-"
    x = own("prsa"); o["prsa"] = "?" if not C["prsa"][t]["ok"] else x[0]["Per"] if x else "-"
    x = tab("kostov"); o["kostov"] = "?" if not C["kostov"][t]["ok"] else "EB table" if x & {"table3", "table4"} else "table2 unvetted" if x else "-"
    k = G["dr3_class"].get(g); o["gaia3_class"] = k["best_class_name"] if k else "-"
    k = G["dr3_eb"].get(g); o["gaia3_eb_P"] = 1 / float(k["frequency"]) if k else "-"
    k = G["dr3_nss"].get(g); o["gaia_nss_P"] = "%.4f" % float(k["period"]) if k else "-"
    o["gaia_nss_type"] = k["nss_solution_type"] if k else "-"
    a = SIM.get(t); o["simbad_source"] = "live 60as"
    if a and a["ok"]:
        r = a["rows"][0] if a["rows"] else None
        v = [r["main_id"], r["otype"], r["_sep"]] if r else ["-"] * 3
    elif t in CACHE:
        r = CACHE[t][0] if CACHE[t] else None; v = [r[0], r[1], "<4"] if r else ["-"] * 3; o["simbad_source"] = "cache 2026-12-25 4as"
    else:
        v = ["?"] * 3; o["simbad_source"] = "?"
    o.update(zip(("simbad_id", "simbad_otype", "simbad_sep"), v))
    on = [h for h in H if h[0]]; eb = [h for h in on if EB(h[1])]
    periods = [h[2] for h in eb if h[2]] + ([float(o["prsa"])] if o["prsa"] not in "?-" else []) + ([o["gaia3_eb_P"]] if o["gaia3_eb_P"] != "-" else [])
    same = [agree(P, p) for p in periods if agree(P, p)]
    listed = o["ijspeert"] == "EB list" or o["kostov"] == "EB table"
    o["verdict"] = ("known-EB-same-P (%s)" % same[0] if same else "known-EB-other-P" if periods else "known-EB-no-P" if eb or listed
                    else "known-variable-other-type" if on or o["gaia3_class"] != "-" else "neighbour-only" if H else "new")
    d = G["dr4_class"].get(g); o["gaia4_class"] = "-" if not d else d["classifier_best_class_name"] + " %.2f" % float(d["classifier_best_class_prob"]) if d["classifier_best_class_name"] else "row, no class given"
    o["af50w_type"] = AF.get(g, "-")
    r = [x for x in C["atlas"][t]["rows"] if x["_sep"] <= 5]; o["atlas_class"] = r[0]["Class"] if r else "-"
    o["wise_var"] = "yes" if own("wise") else "-"
    o["december_flags"] = DEC.get(t) or "-"
    o["verdict_wide"] = o["verdict"]
    if not o["verdict"].startswith("known-EB"):
        if o["gaia4_class"].startswith("ECL") or "_EA" in o["af50w_type"]:
            o["verdict_wide"] = "known-EB-no-P"
        elif o["gaia4_class"][:3] not in ("-", "row") or o["af50w_type"] != "-":
            o["verdict_wide"] = "known-variable-other-type"
    out.append(o)
out.sort(key=lambda o: o["rests_on_two"] != "True")
with open("uncounted38_screen.csv", "w", newline="") as f:
    w = csv.DictWriter(f, list(out[0])); w.writeheader(); w.writerows(out)
for v in ("verdict", "verdict_wide"):
    print(v, dict(Counter(o[v] for o in out)), "| eleven:", dict(Counter(o[v] for o in out if o["rests_on_two"] == "True")))
print("simbad", Counter(o["simbad_source"] for o in out), "kostov", Counter(o["kostov"] for o in out), "ijspeert", Counter(o["ijspeert"] for o in out))
for o in out:
    print(o["rests_on_two"][0], o["tic"], o["duet_P"], o["verdict"], "|", o["verdict_wide"], "|", o["kostov"], o["gaia3_class"], o["gaia_nss_P"], o["gaia4_class"], o["af50w_type"], o["atlas_class"], o["simbad_otype"], "|", o["december_flags"])
