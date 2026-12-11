"""Refold every source and band in an existing asassn_probables output from the light-curve cache.

    python refold_rows.py <old_out.csv> <requests.csv> <new_out.csv>

Keeps the old file's rows (same row_id, source, star_id, band) and recomputes the fold
with the current fold(), so old and new sigma compare line for line. Rows the old run
could not fold (no epochs, failed cone or download) are copied through unchanged.
Nothing is downloaded: a light curve missing from the cache is copied through with a note.
"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from asassn_probables import FIELDS, fold, get_lc  # noqa: E402

old_path, req_path, new_path = sys.argv[1:4]
req = {r["row_id"]: r for r in csv.DictReader(open(req_path, encoding="utf-8"))}
old = list(csv.DictReader(open(old_path, encoding="utf-8")))

with open(new_path, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=FIELDS)
    w.writeheader()
    for r in old:
        rec = dict(r)
        if not r["band"] or not r["mode"]:
            w.writerow(rec)
            continue
        q = req[r["row_id"]]
        P = float(q["eclipse_period_d"])
        t0 = float(q["t0_btjd"]) if q.get("t0_btjd") else None
        dur_h = float(q["primary_duration_h"]) if q.get("primary_duration_h") else 0.05 * P * 24
        half = 0.5 * dur_h / 24 / P
        try:
            if r["star_id"]:
                data = get_lc(star_id=r["star_id"], budget=0)
            else:
                data = get_lc(gaia_dr3=q["gaia_dr3_source_id"], budget=0)
        except RuntimeError:
            rec["note"] = (rec["note"] + "; " if rec["note"] else "") + "light curve not in cache; old row kept"
            w.writerow(rec)
            continue
        if r["band"] not in data:
            rec["note"] = (rec["note"] + "; " if rec["note"] else "") + "band missing on refold; old row kept"
            w.writerow(rec)
            continue
        t, m = data[r["band"]]
        f = fold(t, m, P, t0, half)
        for k in ("mode", "n_in", "phase", "depth_mmag", "others_mean_mmag", "others_sd_mmag", "sigma", "deeper_than", "n_windows"):
            rec[k] = ""
        rec.update({k: (f"{v:.4g}" if isinstance(v, float) else v) for k, v in f.items()})
        rec["depth_ppt"] = f"{0.9210 * f['depth_mmag']:.4g}" if "depth_mmag" in f else ""
        rec["n_epochs"] = len(t)
        w.writerow(rec)
print(f"{len(old)} rows refolded -> {new_path}")
