"""Positive control for the house-wide DR3 pull.

Earthshine's run-59 pull (`reviews/duet-findings/triples/run59-dr3-rv.csv`)
fetched seven of these systems independently, through 5-arcsecond cones on their
table positions, before this one existed. This pull went by exact source_id. The
two routes share nothing but the archive, so agreement on all nine overlapping
columns is a check on the crosswalk, the chunked IN-lists, the VOTable parsing
and the masked-value handling at once.

A pull with no control is a number nobody has reason to believe.

    python3 reviews/2026-12-01-opus-dr3-rv-census/control.py
"""
import csv
import sys

HERE = "reviews/2026-12-01-opus-dr3-rv-census"
THEIRS = "reviews/duet-findings/triples/run59-dr3-rv.csv"
COLS = ["source_id", "parallax", "ruwe", "radial_velocity", "radial_velocity_error",
        "rv_amplitude_robust", "rv_nb_transits", "phot_g_mean_mag", "bp_rp"]
EXACT = {"source_id", "rv_nb_transits"}


def main():
    theirs = {r["system"]: r for r in csv.DictReader(open(THEIRS, encoding="utf-8"))}
    mine = {r["review_id"]: r for r in csv.DictReader(
        open(HERE + "/dr3-rv-all.csv", encoding="utf-8"))}
    bad = 0
    for rid, t in sorted(theirs.items()):
        m = mine.get(rid)
        if m is None:
            print("%-7s MISSING from the house-wide pull" % rid)
            bad += 1
            continue
        diffs = []
        for c in COLS:
            a, b = t[c].strip(), m[c].strip()
            if a == "" and b == "":
                continue
            if a == "" or b == "":
                diffs.append("%s: theirs %r mine %r" % (c, a, b))
            elif c in EXACT:
                if a != b:
                    diffs.append("%s: theirs %s mine %s" % (c, a, b))
            elif abs(float(a) - float(b)) > 1e-6 * max(1.0, abs(float(a))):
                diffs.append("%s: theirs %s mine %s" % (c, a, b))
        print("%-7s %s" % (rid, "identical on all %d columns" % len(COLS)
                           if not diffs else "; ".join(diffs)))
        bad += bool(diffs)
    print()
    print("%d of %d systems agree" % (len(theirs) - bad, len(theirs)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
