"""Summarise asassn_probables.py output: per row, the best target band and any neighbour that eclipses instead.

    python summarize_probables.py run100-probables-asassn.csv [requests.csv] > run100-probables-summary.txt

A row is called "on target" when the target's deeper band has sigma >= 4 at the
tabled t0 (or >= 6 in scan mode, since the scan picks the deepest box: at wrong
periods the scan reaches 6 in 3.5% of bands and the t0 box reaches 4 in 0.5%,
refold/null_test.py), "neighbour" when a neighbour meets the same cut while the target does
not, "nothing" when neither does, and "no data" when no band had 100 epochs.
Depth ratio is the ASAS-SN depth in ppt over the TESS primary depth.
"""
import csv
import sys
from collections import OrderedDict

rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
req = {}
if len(sys.argv) > 2:
    req = {r["row_id"]: r for r in csv.DictReader(open(sys.argv[2], encoding="utf-8"))}


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return float("nan")


by = OrderedDict()
for r in rows:
    by.setdefault(r["row_id"], []).append(r)

summary = []
counts = {"on target": 0, "neighbour": 0, "nothing": 0, "no data": 0}
for rid, rs in by.items():
    tgt = [r for r in rs if r["source"] == "target" and r["sigma"]]
    nbs = [r for r in rs if r["source"] == "neighbour" and r["sigma"]]
    mode = (tgt or nbs or [{}])[0].get("mode", "")
    cut = 4.0 if mode == "t0" else 6.0
    best_t = max(tgt, key=lambda r: f(r["sigma"])) if tgt else None
    best_n = max(nbs, key=lambda r: f(r["sigma"])) if nbs else None
    if best_t is None and not [r for r in rs if r["source"] == "target"]:
        verdict = "no data"
    elif best_t is not None and f(best_t["sigma"]) >= cut:
        verdict = "on target"
    elif best_n is not None and f(best_n["sigma"]) >= cut:
        verdict = "neighbour"
    elif best_t is None:
        verdict = "no data"
    else:
        verdict = "nothing"
    counts[verdict] += 1
    tess = f(best_t["tess_depth_ppt"]) if best_t else (f(best_n["tess_depth_ppt"]) if best_n else float("nan"))
    line = f"{rid:>6} TIC {rs[0]['tic']:>10} {mode:4} {verdict:9}"
    if best_t:
        line += f" | target {best_t['band']} {f(best_t['n_epochs']):.0f} ep {f(best_t['depth_mmag']):+6.1f} mmag {f(best_t['sigma']):+5.1f} sigma ({best_t['deeper_than']}/{best_t['n_windows']}) ratio {f(best_t['depth_ppt'])/tess:4.2f}"
    else:
        line += " | target: no usable band"
    if best_n:
        line += f" | neighbour {best_n['asassn_name']} {f(best_n['sep_arcsec']):.0f}\" mag {best_n['asassn_mag']} {best_n['band']} {f(best_n['depth_mmag']):+6.1f} mmag {f(best_n['sigma']):+5.1f} sigma"
    if rid in req:
        line += f" | {req[rid]['why']}"
    summary.append((verdict, line))

print(f"{len(by)} rows: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
for v in ("on target", "neighbour", "nothing", "no data"):
    print(f"\n== {v} ==")
    for vv, line in summary:
        if vv == v:
            print(line)
