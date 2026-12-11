"""How much of each faint-giant eclipser is already published, and under what name.

A catalogue row within a few arcseconds is not the same fact as "this system is known to
eclipse at this period". Three things are asked of every match:

  distance   -- a row beyond 3" is a neighbour, not the target (ASAS-SN's pixels are 8",
                so its centroids run to 2.5" on a real match; VSX, ZTF and Gaia are sub-arcsecond).
  class      -- eclipsing (E, EA, EB, EC, ESD, EW, E:), rotational (ROT, RS), long-period
                (SR, LPV, M), or other.
  period     -- the catalogued period over the DR4 spectroscopic orbital period. 1 is the
                orbit; 1/2 is one eclipse per fold, which a smooth-variable classifier reads
                as rotation; 2 is the fold a single-eclipse system gets when only one
                conjunction is detectable.

The verdict per system is then the strongest prior claim anyone has made: KNOWN-ECLIPSING
(an eclipsing class at the orbital period or half it), ECLIPSING-WRONG-PERIOD, VARIABLE-ONLY
(a row, no eclipsing claim), or NEW (no row in any catalogue queried).

Reads gaia-novelty.csv, vizier-novelty.csv and simbad.csv; writes novelty-table.csv and a
summary to standard output.

    python novelty.py          (from the repository root)
"""
import csv, os
from collections import defaultdict

HERE = "reviews/2026-12-10-opus-run119-novelty/"
FG = "reviews/duet-findings/faint-giants/"

ECL_CLASSES = ("E", "EA", "EB", "EC", "ESD", "EW", "ELL", "EP")
ROT_CLASSES = ("ROT", "RS", "BY", "SPOT")
LPV_CLASSES = ("SR", "SRA", "SRB", "LPV", "M", "L")


def klass(t):
    t = (t or "").strip().strip(":").upper()
    if not t:
        return ""
    head = t.replace("|", "/").split("/")[0].strip(":")
    if head in ECL_CLASSES or head.startswith("E"):
        return "eclipsing"
    if head in ROT_CLASSES:
        return "rotational"
    if head in LPV_CLASSES:
        return "long-period"
    return "other:" + head


def ratio_label(cat_p, orb_p):
    if not cat_p or not orb_p:
        return ""
    r = cat_p / orb_p
    for target, name in ((1.0, "P"), (0.5, "P/2"), (2.0, "2P"), (1 / 3, "P/3"), (3.0, "3P")):
        if abs(r / target - 1) < 0.02:
            return name
    return "%.3fP" % r


def main():
    ecl = list(csv.DictReader(open(FG + "giant-eclipsers.csv", encoding="utf-8")))
    orbP = {e["source_id"]: float(e["period"]) for e in ecl}
    gaia = {r["source_id"]: r for r in csv.DictReader(open(HERE + "gaia-novelty.csv", encoding="utf-8"))}
    vz = defaultdict(list)
    for r in csv.DictReader(open(HERE + "vizier-novelty.csv", encoding="utf-8")):
        if r["table"] and r["sep_arcsec"]:
            vz[r["source_id"]].append(r)
    sim = {}
    if os.path.exists(HERE + "simbad.csv"):
        sim = {r["source_id"]: r for r in csv.DictReader(open(HERE + "simbad.csv", encoding="utf-8"))}

    out, counts = [], defaultdict(int)
    halves = []
    for e in ecl:
        s, P = e["source_id"], orbP[e["source_id"]]
        g = gaia.get(s, {})
        gaia_eb = g.get("dr4_vari_eb") == "yes" or g.get("dr3_vari_eb") == "yes"
        claims = []
        if gaia_eb:
            gp = g.get("dr4_vari_eb_period_d") or g.get("dr3_vari_eb_period_d")
            claims.append(("Gaia-vari-EB", 0.0, "eclipsing", float(gp) if gp else None))
        for r in vz[s]:
            sep = float(r["sep_arcsec"])
            if sep > 3.0:
                continue
            p = None
            try:
                p = float(r["period_d"]) if r["period_d"] else None
            except ValueError:
                p = None
            claims.append((r["catalogue"], sep, klass(r["type"]), p))

        best, names = "NEW", []
        ecl_at_P = [c for c in claims if c[2] == "eclipsing" and c[3] and ratio_label(c[3], P) in ("P", "P/2", "2P")]
        ecl_any = [c for c in claims if c[2] == "eclipsing"]
        if ecl_at_P:
            best = "KNOWN-ECLIPSING"
        elif ecl_any:
            best = "ECLIPSING-WRONG-PERIOD"
        elif claims:
            best = "VARIABLE-ONLY"
        counts[best] += 1

        for c in claims:
            if c[3] and ratio_label(c[3], P) == "P/2" and c[2] in ("rotational", "long-period"):
                halves.append((s, c[0], c[2], c[3], P))

        out.append({
            "source_id": s, "orbital_period_d": "%.5f" % P,
            "verdict": best,
            "gaia_dr4_vari_eb": g.get("dr4_vari_eb", ""), "gaia_dr3_vari_eb": g.get("dr3_vari_eb", ""),
            "gaia_dr4_class": g.get("dr4_classes", "")[:60], "dr3_source_id": g.get("dr3_source_id", ""),
            "simbad_name": sim.get(s, {}).get("main_id", ""), "simbad_otype": sim.get(s, {}).get("otype", ""),
            "claims": " ; ".join("%s(%.2f\",%s,%s%s)" % (
                c[0], c[1], c[2] or "-", ("P=%.4f" % c[3]) if c[3] else "noP",
                "=" + ratio_label(c[3], P) if c[3] else "") for c in claims),
        })

    with open(HERE + "novelty-table.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    print("%d faint-giant eclipsers\n" % len(ecl))
    for k in ("KNOWN-ECLIPSING", "ECLIPSING-WRONG-PERIOD", "VARIABLE-ONLY", "NEW"):
        print("  %-24s %2d" % (k, counts[k]))
    print("\nA smooth-variable class at exactly half the orbital period (%d):" % len(halves))
    for s, cat, k, p, P in sorted(halves):
        print("  %-20s %-14s %-11s P_cat=%8.4f  P_orb=%8.4f" % (s, cat, k, p, P))


main()
