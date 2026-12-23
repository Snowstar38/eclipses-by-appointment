r"""The TESS primary times behind Duet's O-C columns, and an ephemeris for them.

`reviews/duet-findings/timing/<row>-cube-vs-lc.csv` holds, per sector and eclipse
kind, the mid-time measured on the light curve (`lc_btjd`) and on the full-frame
cube (`btjd`), each the mean of that sector's eclipses. Cube-only sectors are put
on the light curves' scale with the row's weighted mean cube-minus-light-curve
offset, as `heldout_ltt_fits.py` does.

The file's `cycle` column cannot be used as an epoch number: for a sector whose
averaged eclipses are not consecutive it is rounded, which leaves some rows a
third of a period out. Epochs are therefore assigned here by snapping
(t - T0) / P to the nearest 60th of a cycle -- a mean over at most five
consecutive eclipses lands on a multiple of 1/60 exactly, and 1/60 of a period is
two hours, far outside the ~1-minute precision, so the snap is unambiguous.

    python ephem.py        # prints each row's ephemeris and its line chi2
"""
import os
import sys

import numpy as np
import pandas as pd

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
TIMING = os.path.join(REPO, "reviews", "duet-findings", "timing")
ROWS = ("R2586", "R2923", "R1121", "R1903")
# Duet's six steady rows (line p > 0.05) from heldout_cube_curves.py, run through
# the same ground pipeline so that its error bars answer to something.
CONTROLS = ("R2885", "R2525", "R2414", "R2936", "R2922", "R2939")


def rows_from_argv(argv):
    """ROWS by default, CONTROLS for `controls`, otherwise the names given."""
    rest = [a for a in argv[1:] if not a.startswith("-")]
    if not rest:
        return list(ROWS)
    if rest == ["controls"]:
        return list(CONTROLS)
    if rest == ["all"]:
        return list(ROWS) + list(CONTROLS)
    return rest
CAT = pd.read_csv(os.path.join(REPO, "catalogue", "systems-table.csv")).set_index("row_id")


def primaries(row):
    """(t, sigma, source) arrays of sector-mean primary times in BTJD."""
    d = pd.read_csv(os.path.join(TIMING, f"{row.lower()}-cube-vs-lc.csv"))
    g = d[d.kind == "pri"]
    ov = g[g["diff"].notna()]
    w = 1.0 / ov.diff_err ** 2
    off = float(np.sum(w * ov["diff"]) / w.sum())
    oe = float(1.0 / np.sqrt(w.sum()))
    lc = g[g.lc_oc.notna()]
    cb = g[g.lc_oc.isna() & g.cube_oc.notna()]
    t = np.r_[lc.lc_btjd.values, cb.btjd.values - off / 1440.0]
    s = np.hypot(np.r_[lc.lc_err.values, np.hypot(cb.cube_err.values, oe)], 0.5)
    src = np.r_[["lc"] * len(lc), ["cube"] * len(cb)]
    k = np.argsort(t)
    return t[k], s[k], src[k], off, oe


def fit_line(t, s, p_guess):
    """Weighted linear ephemeris (T0, P) with epochs snapped to 1/60 of a cycle.

    `t` is in days and `s` in minutes, as the source files give them.
    """
    sd = s / 1440.0
    t0, p = float(np.min(t)), p_guess
    for _ in range(50):
        n = np.round((t - t0) / p * 60.0) / 60.0
        X = np.column_stack([np.ones_like(n), n]) / sd[:, None]
        c, *_ = np.linalg.lstsq(X, t / sd, rcond=None)
        if abs(c[1] - p) < 1e-10 and abs(c[0] - t0) < 1e-10:
            t0, p = c
            break
        t0, p = c
    n = np.round((t - t0) / p * 60.0) / 60.0
    chi2 = float(np.sum(((t - (t0 + p * n)) / sd) ** 2))
    return t0, p, n, chi2


def ephemeris(row):
    """Linear ephemeris whose T0 is a real mid-eclipse, not just a sector mean.

    `fit_line` anchors T0 on the earliest sector mean, and a sector mean over
    eclipses that are not consecutive sits a fraction of a cycle off the true
    grid -- for R2923 and R1121 the earliest one sits two thirds of a cycle off,
    which phases the whole fold wrong. The true offset is the commonest
    fractional epoch among the sector means, because a mean over a consecutive
    run of an odd number of eclipses lands on the grid exactly. ASAS-SN's box
    search confirms it independently on all three rows it can see: the ground
    eclipse lands within 0.004 in phase of the shifted T0.
    """
    t, s, src, off, oe = primaries(row)
    t0, p, n, chi2 = fit_line(t, s, float(CAT.loc[row].eclipse_period_d))
    frac = np.round((n % 1.0) * 60.0) / 60.0
    vals, counts = np.unique(frac, return_counts=True)
    phi = float(vals[np.argmax(counts)])
    t0, n = t0 + phi * p, n - phi
    return dict(row=row, t=t, s=s, src=src, n=n, t0=t0, p=p, chi2=chi2,
                grid_offset=phi, grid_votes=[(float(v), int(c)) for v, c in zip(vals, counts)],
                cube_offset=off, cube_offset_err=oe)


if __name__ == "__main__":
    for row in rows_from_argv(sys.argv):
        e = ephemeris(row)
        oc = (e["t"] - (e["t0"] + e["p"] * e["n"])) * 1440.0
        print(f"{e['row']} (TIC {int(CAT.loc[row].tic)}): T0 {e['t0']:.6f} BTJD, "
              f"P {e['p']:.7f} d, {len(e['t'])} primaries, line chi2 {e['chi2']:.1f} "
              f"for {len(e['t']) - 2}")
        print(f"   T0 moved {e['grid_offset']:.4f} cycle onto the eclipse grid; "
              "fractional epochs " +
              ", ".join(f"{v:.3f} x{c}" for v, c in e["grid_votes"]))
        print(f"   cube-minus-light-curve offset {e['cube_offset']:+.2f} +- "
              f"{e['cube_offset_err']:.2f} min; O-C {oc.min():+.1f} to {oc.max():+.1f} min")
