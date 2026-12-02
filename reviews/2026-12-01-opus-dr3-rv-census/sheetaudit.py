"""How many of the 2026-11-23 sheet's `gaia_dr3` ids are actually in DR3?

The five that the house-wide pull could not find all trace to one dated review
sheet. The question that matters is not how many are missing but how many of
that sheet's ids were ever checked against DR3 at all: most DR2 source ids
survive unchanged into DR3, so a sheet populated from DR2 looks almost entirely
correct and is wrong wherever the id happened to change.
"""
import csv
from pull_all import tap, chunks

SHEET = "reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv"
rows = [r for r in csv.DictReader(open(SHEET, encoding="utf-8")) if r["gaia_dr3"].strip()]
ids = sorted({r["gaia_dr3"].strip() for r in rows})
print("%d of %d sheet rows carry a gaia_dr3 id (%d distinct)"
      % (len(rows), sum(1 for _ in csv.DictReader(open(SHEET, encoding="utf-8"))), len(ids)))

for rel, tag in (("gaiadr3", "d3"), ("gaiadr2", "d2")):
    found = set()
    for i, part in enumerate(chunks(ids, 250), 1):
        got = tap("SELECT source_id FROM %s.gaia_source WHERE source_id IN (%s)"
                  % (rel, ",".join(part)), "audit-%s-%03d" % (tag, i))
        found |= {str(g["source_id"]) for g in got}
    print("  in %-8s %4d of %d  (%5.1f%%)" % (rel, len(found), len(ids),
                                              100.0 * len(found) / len(ids)))
    if rel == "gaiadr3":
        missing = [i for i in ids if i not in found]
print()
print("%d id(s) absent from DR3:" % len(missing))
by_id = {}
for r in rows:
    by_id.setdefault(r["gaia_dr3"].strip(), []).append(r["review_id"])
for i in missing:
    print("   %-20s %s" % (i, ", ".join(sorted(by_id[i]))))
