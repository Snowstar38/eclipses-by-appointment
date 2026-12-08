"""Write the request subset that still needs a neighbour pass.

    python neighbour_pass.py run100-probables-asassn.csv requests.csv out.csv

Keeps the rows whose target did not reach the on-target cut (sigma >= 4 at a
tabled t0, >= 5 in scan mode) or had no usable band, so the neighbour pass
spends downloads only where attribution is still open.
"""
import csv
import sys

res, req, out = sys.argv[1:4]
best = {}
seen = set()
for r in csv.DictReader(open(res, encoding="utf-8")):
    seen.add(r["row_id"])
    if r["source"] != "target" or not r["sigma"]:
        continue
    cut = 4.0 if r["mode"] == "t0" else 5.0
    ok = float(r["sigma"]) >= cut
    best[r["row_id"]] = best.get(r["row_id"], False) or ok
rows = list(csv.DictReader(open(req, encoding="utf-8")))
keep = [r for r in rows if r["row_id"] in seen and not best.get(r["row_id"], False)]
with open(out, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(keep)
print(f"{len(rows)} requested, {len(seen)} folded, {sum(best.values())} on target, {len(keep)} for the neighbour pass")
