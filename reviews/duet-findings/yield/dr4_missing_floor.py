"""How many of the fresh-band yield targets find no Gaia DR4 two-body row because the
join was made on Gaia DR3 source_id, rather than because DR4 dropped the orbit?

    python dr4_missing_floor.py > dr4-missing-floor-output.txt

Reads Fable 5.1's DR4 table for the 2,173 yield targets
(reviews/2026-12-04-fable51-dec4-asks/lowm2_dr4.csv), whose DR4 rows were fetched by
DR3 source_id. A DR3 id that DR4 retired returns nothing in every DR4 table, whatever the
orbit's quality, so its share is flat in DR3 significance; an orbit that DR4 dropped as
weak is concentrated at low significance. The script measures both.
"""
import csv, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "2026-12-04-fable51-dec4-asks", "lowm2_dr4.csv")
R = list(csv.DictReader(open(SRC)))
for r in R:
    r["sig"] = float(r["dr3_sig"]); r["none"] = not r["dr4_types"]; r["norv"] = not r["rv_epochs"]

bins = [0, 10, 15, 20, 30, 50, 100, 1e9]
print("Yield targets with no DR4 nss_two_body_orbit row (joined on DR3 source_id), by DR3 significance")
print("  sig        n  noNSS  share   noNSS and no DR4 RV statistics")
for lo, hi in zip(bins, bins[1:]):
    g = [r for r in R if lo <= r["sig"] < hi]
    a = sum(r["none"] for r in g); b = sum(r["none"] and r["norv"] for r in g)
    print("  %3d-%-5s %4d  %4d   %.3f   %4d" % (lo, ("%d" % hi) if hi < 1e8 else "", len(g), a, a / len(g), b))

hi_ = [r for r in R if r["sig"] >= 10]
k = sum(r["none"] for r in hi_); n = len(hi_); p = k / n
# chi-square of constancy across the bins above 10
chi = 0; dof = -1
for lo, hi in zip(bins[1:], bins[2:]):
    g = [r for r in R if lo <= r["sig"] < hi]
    if not g: continue
    e = p * len(g); o = sum(r["none"] for r in g)
    chi += (o - e) ** 2 / (e * (1 - p)); dof += 1
print("\nAt significance >= 10: %d of %d (%.3f +- %.3f) have no row; constancy chi2 %.2f on %d dof" % (k, n, p, math.sqrt(p * (1 - p) / n), chi, dof))
lo_ = [r for r in R if r["sig"] < 10]
kl = sum(r["none"] for r in lo_)
print("Below 10: %d of %d (%.3f); the floor predicts %.1f, so about %.0f are orbits DR4 dropped" % (kl, len(lo_), kl / len(lo_), p * len(lo_), kl - p * len(lo_)))
print("Floor over all %d targets: %.0f expected without a row from the identifier alone" % (len(R), p * len(R)))

f = [r for r in R if r["grp"] == "found"]
print("\nFound eclipsers: %d, with no row %d (floor predicts %.1f)" % (len(f), sum(r["none"] for r in f), p * len(f)))
for r in f:
    if r["dr4_P_match"] != "True":
        print("  TIC %-10s DR3 %s  sig %5.1f  DR4 types '%s'  DR4 RV epochs '%s'" % (r["tic"], r["source_id"], r["sig"], r["dr4_types"], r["rv_epochs"]))
