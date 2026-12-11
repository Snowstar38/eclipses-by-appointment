"""Gaia's published eclipsing-binary periods for these systems, against the measured one.

The 48 faint-giant eclipsers have periods measured from individual eclipses in ZTF and
TESS (giant-tess.csv, P_tess, good to about 5e-5 d), so every Gaia vari_eclipsing_binary
row for one of them is a published number with a better one to check it against. The
check is also its own control: a release whose convention were misread would miss on
every row, not on five.

Writes eb-periods.csv.

    python eb_periods.py          (from the repository root)
"""
import csv

HERE = "reviews/2026-12-10-opus-run119-novelty/"
FG = "reviews/duet-findings/faint-giants/"

g = list(csv.DictReader(open(HERE + "gaia-novelty.csv", encoding="utf-8")))
tess = {r["source_id"]: r for r in csv.DictReader(open(FG + "giant-tess.csv", encoding="utf-8"))}
orb = {r["source_id"]: float(r["period"]) for r in csv.DictReader(open(FG + "giant-eclipsers.csv", encoding="utf-8"))}

rows = []
for x in g:
    s = x["source_id"]
    for col, rel in (("dr4_vari_eb_period_d", "DR4"), ("dr3_vari_eb_period_d", "DR3")):
        if not x[col]:
            continue
        Pg = float(x[col])
        t = tess.get(s, {})
        Pm = float(t["P_tess"]) if t.get("P_tess") else orb[s]
        src = "ZTF+TESS eclipses" if t.get("P_tess") else "DR4 spectroscopic orbit"
        r = Pg / Pm
        agrees = abs(r - 1) < 0.01 or abs(r - 0.5) < 0.01 or abs(r - 2) < 0.02
        rows.append(dict(source_id=s, release=rel, P_published_d="%.5f" % Pg,
                         P_measured_d="%.5f" % Pm, measured_from=src,
                         ratio="%.4f" % r, agrees="yes" if agrees else "no",
                         n_tess_events=t.get("n_events", "")))

with open(HERE + "eb-periods.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

bad = [r for r in rows if r["agrees"] == "no"]
print("%d published Gaia eclipsing-binary periods for these 48 systems" % len(rows))
print("  agreeing with the measured period (or its half or double): %d" % (len(rows) - len(bad)))
print("  not: %d" % len(bad))
for r in bad:
    print("    %-20s %s  published %s  measured %s  ratio %s  (%s events)"
          % (r["source_id"], r["release"], r["P_published_d"], r["P_measured_d"], r["ratio"], r["n_tess_events"]))
