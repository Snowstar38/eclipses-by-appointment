"""ASAS-SN nights of R8508 inside the predicted outer-crossing windows.
    python r8508_crossings.py
The windows are 56 to 102 d after BTJD 1562.41 + 308.05 n, and the mirror windows 56 to 102 d
before (the other orientation). For every window that ASAS-SN covers, each night's median
magnitude is compared with the star's median outside all windows, in units of the nightly
scatter; nights 3 sigma fainter are flagged. A dimmed night pins the crossing date.
"""
import csv, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "duet-dec8-asks"))
import asassn_probables as ap
T0, P = 1562.41, 308.05
lc = ap.get_lc(gaia_dr3=5404827359741334016)
def year(btjd):
    return 2000 + (btjd + 2457000 - 2451544.5) / 365.25
for band in ("V", "g"):
    t, m = lc[band]
    # 5-sigma clip on the band
    med, mad = np.median(m), 1.4826 * np.median(np.abs(m - np.median(m)))
    k = np.abs(m - med) < 5 * max(mad, 0.01)
    t, m = t[k], m[k]
    night = np.floor(t - 0.5)
    nights = sorted(set(night))
    nt = np.array([np.median(t[night == n]) for n in nights]); nm = np.array([np.median(m[night == n]) for n in nights])
    nn = np.array([(night == n).sum() for n in nights])
    inwin = np.zeros(len(nt), bool); which = np.full(len(nt), None)
    for n in range(-8, 8):
        for sign, label in ((1, "after"), (-1, "before")):
            lo, hi = T0 + n * P + sign * 56, T0 + n * P + sign * 102
            if sign < 0: lo, hi = hi, lo
            sel = (nt >= lo) & (nt <= hi)
            inwin |= sel
            for i in np.where(sel)[0]: which[i] = (n, label)
    base = np.median(nm[~inwin]); sig = 1.4826 * np.median(np.abs(nm[~inwin] - base))
    print(f"{band}: {len(nt)} nights {year(nt.min()):.2f}-{year(nt.max()):.2f}, out-of-window median {base:.3f}, nightly scatter {1000*sig:.0f} mmag; {inwin.sum()} nights in windows")
    for n in range(-8, 8):
        for sign, label in ((1, "after"), (-1, "before")):
            lo, hi = sorted((T0 + n * P + sign * 56, T0 + n * P + sign * 102))
            sel = (nt >= lo) & (nt <= hi)
            if not sel.sum():
                continue
            z = (nm[sel] - base) / sig
            dim = [(round(float(nt[sel][i]), 1), f"{year(nt[sel][i]):.3f}", round(float(nm[sel][i] - base), 3), int(nn[sel][i])) for i in np.where(z > 3)[0]]
            edges = np.concatenate(([lo], nt[sel], [hi])); gap = float(np.diff(edges).max())
            print(f"  n={n:+d} {label}: BTJD {lo:.0f}-{hi:.0f} ({year(lo):.2f}-{year(hi):.2f}): {sel.sum()} nights, longest gap {gap:.1f} d, median {1000*np.median(nm[sel]-base):+.0f} mmag, {(z>3).sum()} night(s) > 3 sigma faint" + (f": {dim}" if dim else ""))
    # the whole-series check: every night > 3 sigma faint, in or out of a window
    allz = (nm - base) / sig
    out = [(round(float(nt[i]), 1), f"{year(nt[i]):.3f}", round(float(nm[i] - base), 3), int(nn[i]), "in window" if inwin[i] else "outside") for i in np.where(allz > 3)[0]]
    print(f"  all nights > 3 sigma faint ({len(out)}): {out}")
