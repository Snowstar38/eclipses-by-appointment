"""Null calibration of fold(): scan-mode sigma at wrong periods, old grid against the new scan.

    python null_test.py <old_out.csv> <requests.csv> [--t0]

For every target row with a cached light curve, folds each band at three periods that are not
the catalogue's (P x 1.2371, x 0.7183, x 1.8137, x 0.6029; none near a simple ratio) with the row's own window width, in scan mode (or
t0 mode with --t0: the tabled t0 at a wrong period is a random phase), and reports the
distribution of the resulting sigma for the old fold() (asassn_old.py beside this file) and
the current one. The fraction above the on-target cut is the false-alarm rate per row.
"""
import csv
import os
import sys

import numpy as np

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
sys.path.insert(1, os.path.join(here, ".."))
import asassn_old  # noqa: E402
import asassn_probables as cur  # noqa: E402

old_path, req_path = sys.argv[1:3]
use_t0 = "--t0" in sys.argv
req = {r["row_id"]: r for r in csv.DictReader(open(req_path, encoding="utf-8"))}
seen = set()
res = {"old": [], "new": []}
for r in csv.DictReader(open(old_path, encoding="utf-8")):
    if r["source"] != "target" or not r["band"] or not r["star_id"] or (r["row_id"], r["band"]) in seen:
        continue
    seen.add((r["row_id"], r["band"]))
    q = req[r["row_id"]]
    P = float(q["eclipse_period_d"])
    has_t0 = bool(q.get("t0_btjd"))
    if use_t0 != has_t0:
        continue
    t0 = float(q["t0_btjd"]) if use_t0 else None
    dur_h = float(q["primary_duration_h"]) if q.get("primary_duration_h") else 0.05 * P * 24
    half = 0.5 * dur_h / 24 / P
    try:
        data = cur.get_lc(star_id=r["star_id"], budget=0)
    except RuntimeError:
        continue
    if r["band"] not in data:
        continue
    t, m = data[r["band"]]
    for fac in (1.2371, 0.7183, 1.8137, 0.6029):
        for name, mod in (("old", asassn_old), ("new", cur)):
            f = mod.fold(t, m, P * fac, t0, half)
            if "sigma" in f and np.isfinite(f["sigma"]):
                res[name].append(f["sigma"])
cut = 4.0 if use_t0 else 5.0
print(f"{'t0' if use_t0 else 'scan'} mode, {len(seen)} (row, band) pairs, four wrong periods each")
for name in ("old", "new"):
    s = np.array(res[name])
    print(f"  {name}: n {len(s)}, median {np.median(s):+.2f}, p95 {np.percentile(s, 95):+.2f}, p99 {np.percentile(s, 99):+.2f}, max {s.max():+.2f}")
    print("        above " + ", ".join(f"{c:.0f}: {100 * (s >= c).mean():.1f}%" for c in (cut, 5, 6, 7, 8, 10)))
