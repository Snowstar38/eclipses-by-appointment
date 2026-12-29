"""Eclipse depth year by year in ASAS-SN V3 photometry, at a fixed period.
    python yearly.py <label> <P_d> [--t0 BTJD] [--half 0.03] [--band g,V]
Reads the cached light curve (asassn_fetch.py). For each band: with --t0 the box sits at the
eclipse phase of that ephemeris, else the fold at P over all years gives the phase of the deepest
box (half-width --half in phase, stepped at a tenth of it);
then for each calendar year the median magnitude inside that box minus the median of the
same year's points outside the box, with the error from the out-of-box scatter divided by
the square root of the in-box count. A year whose box holds fewer than 4 points is marked
thin. Positive depth = fainter in the box. Times are BTJD.
"""
import csv, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "duet-dec8-asks"))
import asassn_probables as ap
a = sys.argv[1:]
label, P = a[0], float(a[1])
HALF = float(a[a.index("--half") + 1]) if "--half" in a else 0.03
BANDS = (a[a.index("--band") + 1] if "--band" in a else "g,V").split(",")
T0 = float(a[a.index("--t0") + 1]) if "--t0" in a else None
star = next(s for s in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stars.csv"))) if s["label"] == label)
lc = ap.get_lc(gaia_dr3=int(star["gaia_dr3"]))
def year(btjd):
    return 2000 + (btjd + 2457000 - 2451544.5) / 365.25
for band in BANDS:
    if band not in lc:
        print(label, band, "no data"); continue
    t, m = lc[band]
    t, m = t[np.isfinite(m)], m[np.isfinite(m)]
    # 5-sigma clip on the whole band
    med, mad = np.median(m), 1.4826 * np.median(np.abs(m - np.median(m)))
    keep = np.abs(m - med) < 5 * max(mad, 0.01)
    t, m = t[keep], m[keep]
    ph = ((t - (T0 or 0)) / P) % 1
    best = None
    for c in ([0.0] if T0 is not None else np.arange(0, 1, HALF / 10)):
        inn = np.abs(((ph - c + 0.5) % 1) - 0.5) < HALF
        if inn.sum() < 5:
            continue
        d = np.median(m[inn]) - np.median(m[~inn])
        if best is None or d > best[0]:
            best = (d, c, inn.sum())
    d, c, n = best
    inn = np.abs(((ph - c + 0.5) % 1) - 0.5) < HALF
    print(f"{label} {band}: {len(m)} points {year(t.min()):.1f}-{year(t.max()):.1f}, P {P} d, {"box at the eclipse phase" if T0 is not None else "deepest box at phase"} {c:.3f} (half {HALF}): {1000*d:.0f} mmag from {n} points; out-of-box scatter {1000*np.std(m[~inn]):.0f} mmag")
    yrs = np.floor(year(t)).astype(int)
    for y in sorted(set(yrs)):
        sel = yrs == y
        i, o = sel & inn, sel & ~inn
        if i.sum() == 0:
            print(f"   {y}: no points in the box ({o.sum()} outside)"); continue
        dep = np.median(m[i]) - np.median(m[o]) if o.sum() >= 5 else float("nan")
        err = np.std(m[o]) / np.sqrt(i.sum()) if o.sum() >= 5 else float("nan")
        flag = " thin" if i.sum() < 4 else ""
        print(f"   {y}: depth {1000*dep:6.0f} +- {1000*err:3.0f} mmag  ({i.sum()} in box, {o.sum()} out){flag}")
