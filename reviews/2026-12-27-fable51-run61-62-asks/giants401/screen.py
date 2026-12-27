"""Joins the raw_*.json answers into giants401_screen.csv, one row per target.

A catalogue row belongs to the target when it carries the target's Gaia id, or lies within 1.5 arcsec, or is listed in BLEND
(ASAS-SN positions up to 6.6 arcsec off whose brightness only the target has); any other row within 20 arcsec is a neighbour's.
Eclipsing claims: types E*, Gaia's vari_eclipsing_binary and class ECL, Gaia's EclipsingBinary orbit solutions, IJspeert's
candidate table, Prsa, Kostov's tables 3 and 4, SIMBAD EB*. A period agrees when it is within 1% of P, P/2 or 2P.
A neighbour's eclipsing entry whose period agrees counts as the target's signal (known-EB-same-P) and the detail says so.
'?' is a cell nobody could ask; blank is asked and absent."""
import collections, json, os, re
from common import *
J = lambda n: json.load(open(HERE + n)) if os.path.exists(HERE + n) else {}
V, G, S, TIC, IJ = J("raw_vizier.json"), J("raw_gaia.json"), J("raw_simbad.json"), J("raw_tic.json"), J("raw_ijspeert_periods.json")
T = targets()
D3 = {r["source_id"]: r["dr3_source_id"] for r in G["map"] if r["probable_match"] == "true"}
src3 = {r["source_id"]: r for r in G["src3"]}
def by(n):
    d = collections.defaultdict(list)
    for r in G[n]: d[r["source_id"]].append(r)
    return d
cl3, eb3, cl4, eb4, nss3, nss4 = map(by, ("cl3", "eb3", "cl4", "eb4", "nss3", "nss4")); var4 = {r["source_id"] for r in G["var4"]}
BLEND = {("asassn", "4264320780198503424"), ("asassn", "2051687739661062400"), ("asassn", "3034718445622184192")}
F = lambda x: float(x) if x not in (None, "") else None
def rel(p, P):
    """'P', 'P/2' or '2P' when p agrees with P that way, else ''."""
    return next((n for n, k in (("P", 1), ("P/2", .5), ("2P", 2)) if p and abs(p / (P * k) - 1) <= .01), "")
def is_eb(t): return any(re.match(r"(E|EA|EB|EW|EC|ED|ESD)(/|:|$)", x) for x in re.split(r"[|+]", (t or "").strip()))
VARSIMBAD = re.compile(r"(V\*|LP|Mi|RS|BY|Ro|Ir|Er|Pu|Ce|cC|RR|dS|gD|El|a2|bC|CV|Sy|No|Or|TT|RV|WV|SX|LM|Fl)[*?]?\??$")
pf = lambda p: "" if p is None else "%.6g" % p

def rows(cat, t):
    """(target's rows, neighbours' rows) of a catalogue, nearest first, or None when the cone failed."""
    k, v = t["source_id"], V.get(cat, {}).get(t["source_id"])
    if not isinstance(v, list): return None
    a, b = [], []
    for x in sorted(v, key=lambda x: float(x["_r"])):
        i = x.get("Source") or x.get("GaiaDR3") or (re.findall(r"^Gaia DR3 (\d+)", x.get("Name", "")) or [""])[0]
        (a if i in (k, D3[k]) or float(x["_r"]) <= 1.5 or ((cat, k) in BLEND) else b).append(x)
    return a, b

out = []
for t in T:
    k, P = t["source_id"], float(t["P"] or t["P_gaia"]); d = D3[k]; s3 = src3[d]; o = dict(source_id=k)
    # claims: (eclipsing?, catalogue, name, type, period, sep, neighbour?)
    C = []; unasked = []
    tic = t["tic"].split(".")[0]; ts = "duet" if tic else ""
    if not tic:
        v = TIC.get(k)
        if isinstance(v, list):
            m = [x for x in v if x["GAIA"] in (k, d)]
            if m: tic, ts = m[0]["TIC"], "vizier-tic"
        else: tic = ts = "?"
    o.update(tic=tic, tic_source=ts, ra="%.6f" % t["ra"], dec="%.6f" % t["dec"], G="%.3f" % F(s3["phot_g_mean_mag"]), dr3_source_id=d, duet_P=t["P"] or "Gaia:" + t["P_gaia"], duet_grade=t["grade"])
    for cat, nm, ty, pe in (("vsx", "Name", "Type", "Period"), ("asassn", "ASASSN-V", "Type", "Per"), ("ztf", "ID", "Type", "Per")):
        r = rows(cat, t)
        if r is None:
            unasked.append(cat); o.update({f"{cat}_{c}": "?" for c in ("name", "type", "P", "sep")}); continue
        for nb, q in enumerate(r):
            for x in q:
                sus = x["_table"].endswith("table3"); per = F(x.get(pe)) or (F(x.get("Per-r")) or F(x.get("Per-g")) if sus else None)
                name = ("ASASSN-V " if cat == "asassn" else "") + x[nm]; typ = "suspected" if sus else x.get(ty) or "untyped"
                C.append((is_eb(typ), {"vsx": "VSX", "asassn": "ASAS-SN", "ztf": "ZTF"}[cat], name, typ, per, float(x["_r"]), nb))
        # the cell shows the target's own row if it has one, a typed row before a suspected one, else the nearest neighbour's
        c = sorted((c for c in C if c[1].replace("-", "").lower().startswith(cat[:3])), key=lambda c: (c[6], c[3] == "suspected", c[5]))
        o.update(dict(zip((f"{cat}_{x}" for x in ("name", "type", "P", "sep")), (c[0][2], c[0][3], pf(c[0][4]), "%.2f" % c[0][5]) if c else [""] * 4)))
    r = cl3.get(d, []); o["gaia3_class"] = r[0]["best_class_name"] if r else ""; o["gaia3_class_score"] = "%.2f" % F(r[0]["best_class_score"]) if r else ""
    if r: C.append((o["gaia3_class"] == "ECL", "Gaia DR3 class", d, o["gaia3_class"], None, 0, 0))
    p = 1 / F(eb3[d][0]["frequency"]) if d in eb3 else None; o["gaia3_eb_P"] = pf(p)
    if p: C.append((True, "Gaia DR3 vari_eb", d, "EB", p, 0, 0))
    r = sorted({x["classifier_best_class_name"] for x in cl4.get(k, []) if x["classifier_best_class_name"]}); o["gaia4_class"] = "|".join(r)
    o["gaia4_class_prob"] = "|".join("%.2f" % max(float(x["classifier_best_class_prob"]) for x in cl4[k] if x["classifier_best_class_name"] == c) for c in r)
    for x in r: C.append((x == "ECL", "Gaia DR4 class", k, x, None, 0, 0))
    p = 1 / F(eb4[k][0]["frequency"]) if k in eb4 else None; o["gaia4_eb_P"] = pf(p)
    if p: C.append((True, "Gaia DR4 vari_eb", k, "EB", p, 0, 0))
    n = [("DR3", x["period"]) for x in nss3.get(d, []) if x["nss_solution_type"].startswith("Eclipsing")] + [("DR4", x["period"]) for x in nss4.get(k, []) if x["solution_type"].startswith("Eclipsing")]
    o["gaia_nss_eb"] = "; ".join("%s %s" % (a, pf(F(b))) for a, b in n)
    for a, b in n: C.append((True, f"Gaia {a} NSS EclipsingBinary", k, "EB", F(b), 0, 0))
    o["gaia_var_flags"] = "|".join(x for x, y in (("DR3", s3["phot_variable_flag"] == "VARIABLE"), ("DR4", k in var4)) if y)
    # neighbours in Gaia DR3's class and eclipsing tables, from the VizieR cones
    for cat, lab in (("gaia3cl", "Gaia DR3 class"), ("gaia3eb", "Gaia DR3 vari_eb")):
        r = rows(cat, t)
        for x in (r[1] if r else []): C.append((cat == "gaia3eb" or x["Class"] == "ECL", lab, x["Source"], x.get("Class", "EB"), 1 / float(x["Freq"]) if cat == "gaia3eb" else None, float(x["_r"]), 1))
    r = rows("ijspeert", t); o["ijspeert"] = "?" if r is None else ""
    for x in IJ.get(k, []):
        ps = [F(x.get(f"Per{s}y{y}")) for s in ("SPOC", "QLP") for y in "1234"]; ps = [p for p in ps if p and p > 0]
        p = next((p for p in ps if rel(p, P)), ps[0] if ps else None); o["ijspeert"] = "TIC %s P %s sep %.2f" % (x["TIC"], pf(p), float(x["_r"]))
        C.append((True, "IJspeert 2024", "TIC " + x["TIC"], "EB candidate", p, float(x["_r"]), int(x["GaiaDR3"] != d)))
    r = rows("prsa", t); o["prsa"] = "?" if r is None else ""
    for nb, q in enumerate(r or ()):
        for x in q:
            n = "TIC " + x["TIC"].lstrip("0"); o["prsa"] = "%s P %s sep %.2f" % (n, pf(F(x["Per"])), float(x["_r"])); C.append((True, "Prsa 2022", n, "EB", F(x["Per"]), float(x["_r"]), nb))
    r = rows("kostov", t); o["kostov"] = "?" if r is None else ""
    for nb, q in enumerate(r or ()):
        for x in q:
            if x["_table"].endswith("table2"):
                if not nb: o["kostov"] = o["kostov"] or "unvetted list"
            else: C.append((True, "Kostov 2025", "TIC " + x["TIC"], "EB", F(x.get("Per") or x.get("Per-TESS")), float(x["_r"]), nb)); o["kostov"] = "EB TIC " + x["TIC"]
    v = S.get(k)
    if isinstance(v, list):
        x = v[0] if v else None; o.update(simbad_id=x["main_id"] if x else "", simbad_otype=x["otype"] if x else "", simbad_sep="%.2f" % x["sep"] if x else "")
        for x in v:
            ot = x["otype"]; nb = int(x["sep"] > 1.5)
            if ot.startswith("EB") or VARSIMBAD.match(ot): C.append((ot.startswith("EB"), "SIMBAD", x["main_id"], ot, None, x["sep"], nb))
    else: o.update(simbad_id="?", simbad_otype="?", simbad_sep="?"); unasked.append("simbad")
    say = lambda c: "%s %s [%s]%s%s" % (c[1], c[2], c[3], " P %s%s" % (pf(c[4]), " = " + rel(c[4], P) if rel(c[4], P) else " (%.3f P)" % (c[4] / P)) if c[4] else " no period", " on a neighbour at %.1f\"" % c[5] if c[6] else "")
    own = [c for c in C if not c[6]]; eb = [c for c in own if c[0]]
    same = [c for c in C if c[0] and rel(c[4], P)]
    if same: vd, use = "known-EB-same-P", same + [c for c in eb if c not in same]
    elif any(c[4] for c in eb): vd, use = "known-EB-other-P", eb
    elif eb: vd, use = "known-EB-no-P", eb + [c for c in own if not c[0]]
    elif own: vd, use = "known-variable-other-type", own
    elif C: vd, use = "neighbour-only", C
    else: vd, use = "new", []
    o["claims"] = "; ".join(map(say, use)); o["not_asked"] = "|".join(unasked); o["verdict"] = vd
    o["_C"] = C; out.append(o)
if __name__ == "__main__":
    with open(HERE + "giants401_screen.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, [c for c in out[0] if c != "_C"], extrasaction="ignore", lineterminator="\n"); w.writeheader(); w.writerows(out)
    print(collections.Counter(o["verdict"] for o in out), len(out))
    print("not asked", collections.Counter(o["not_asked"] for o in out))
