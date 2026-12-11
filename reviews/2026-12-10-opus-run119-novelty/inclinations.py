"""Gaia's own photometric inclination against the one the ZTF eclipse fit derives.

None of the 48 faint-giant eclipsers is an AstroSpectroSB1 solution -- all 48 are plain
SB1, which carries no inclination -- so the asked-for column is empty by construction. Five
of them do carry a second DR4 non-single-star solution of type EclipsingBinary, which is a
photometric orbit and does give an inclination, from Gaia's G light curve rather than ZTF's
g and r. That is an independent measurement of the same geometry, so it is worth comparing
with the a/R1 and b0 of giant-eclipse-fits.csv, where i = arccos(b0 / (a/R1)).

Writes inclination-check.csv.

    python inclinations.py          (from the repository root)
"""
import csv, math

HERE = "reviews/2026-12-10-opus-run119-novelty/"
FG = "reviews/duet-findings/faint-giants/"

fit = {r["source_id"]: r for r in csv.DictReader(open(FG + "giant-eclipse-fits.csv", encoding="utf-8"))}
ecl = {r["source_id"]: r for r in csv.DictReader(open(FG + "giant-eclipsers.csv", encoding="utf-8"))}
tess = {r["source_id"]: r for r in csv.DictReader(open(FG + "giant-tess.csv", encoding="utf-8"))}
inc = [r for r in csv.DictReader(open(HERE + "gaia-inclinations.csv", encoding="utf-8"))
       if r["set"] == "eclipser" and r["solution_type"] == "EclipsingBinary"]

rows = []
for r in sorted(inc, key=lambda x: float(fit[x["source_id"]]["b0"])):
    s = r["source_id"]
    f = fit[s]
    Pg, Po = float(r["period"]), float(ecl[s]["period"])
    ig, ie = float(r["inclination"]), float(f["inc"])
    rows.append(dict(source_id=s, P_orbit_d="%.5f" % Po, P_gaia_eb_solution_d="%.5f" % Pg,
                     period_ratio="%.5f" % (Pg / Po),
                     i_ztf_fit_deg="%.2f" % ie, i_gaia_deg="%.2f" % ig,
                     i_gaia_err_deg="%.2f" % float(r["inclination_error"]),
                     delta_deg="%+.2f" % (ig - ie),
                     b0="%.3f" % float(f["b0"]), b0_err="%.3f" % float(f["b0_err"]),
                     aR="%.3f" % float(f["aR"]), k="%.4f" % float(f["k"]),
                     chi2r=f["chi2r"][:5], n_tess_events=tess.get(s, {}).get("n_events", "")))

with open(HERE + "inclination-check.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

d = [float(r["delta_deg"]) for r in rows]
print("%d systems with both an inclination from Gaia and one from the ZTF fit" % len(rows))
print("period ratios: %s" % ", ".join(r["period_ratio"] for r in rows))
print("i_gaia - i_fit: %s" % ", ".join(r["delta_deg"] for r in rows))
print("mean %+.2f deg, Gaia higher in %d of %d; the largest Gaia error bar is %.1f deg"
      % (sum(d) / len(d), sum(1 for x in d if x > 0), len(d),
         max(float(r["i_gaia_err_deg"]) for r in rows)))
print("b0 ascending: %s" % ", ".join("%s(%s)" % (r["b0"], r["delta_deg"]) for r in rows))
