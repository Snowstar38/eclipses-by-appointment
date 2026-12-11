"""Fold ASAS-SN Sky Patrol V3 photometry of catalogue systems at their eclipse ephemerides.

    python asassn_probables.py <rows.csv> <out.csv> [--neighbours] [--budget 450]

rows.csv carries row_id, tic, gaia_dr3_source_id, ra_deg, dec_deg, gaia_g_mag,
eclipse_period_d, t0_btjd (may be blank), tess_primary_depth_ppt,
primary_duration_h (may be blank). For each row: a 30-arcsec ASAS-SN cone, the
target's light curve (nearest source within 3 arcsec, else the Gaia DR3 id), and
a fold per band at the catalogue period. With t0 the box sits at phase 0 and its
depth is compared with every other window of the same width (mean and scatter of
those windows give the error); without t0 the box scans the fold and the deepest
window is reported with its rank among the rest, which is a maximum statistic and
is labelled so. Duration defaults to 5% of the period when the row has none.
--neighbours also folds every other ASAS-SN source in the cone, so an eclipse
that is really on a neighbour shows there instead.

Light curves cache under sky/data/fable51-asassn-probables/<star_id>.csv; cones
under cones/<tic>.json. Rows already in out.csv are skipped on a rerun. Requests
are spaced to stay under the anonymous 30-per-minute allowance and the run stops
at --budget light-curve downloads (the daily allowance is 500).
"""
import csv
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, "C:/Home/tools")
from asassn3 import cone, lightcurve  # noqa: E402

CACHE = "C:/Home/sky/data/fable51-asassn-probables"
MASK = 0x617
MIN_GAP = 2.2  # seconds between requests: 30 a minute allowed
_last = [0.0]
_downloads = [0]


def paced():
    wait = _last[0] + MIN_GAP - time.time()
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.time()


def get_cone(tic, ra, dec):
    path = os.path.join(CACHE, "cones", f"{tic}.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    paced()
    rows = cone(ra, dec, radius=30)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rows, fh)
    return rows


def get_lc(star_id=None, gaia_dr3=None, budget=450):
    key = str(star_id if star_id is not None else f"gaia{gaia_dr3}")
    path = os.path.join(CACHE, f"{key}.csv")
    if not os.path.exists(path):
        if _downloads[0] >= budget:
            raise RuntimeError("download budget reached")
        paced()
        text = lightcurve(star_id=star_id, gaia_dr3=gaia_dr3)
        _downloads[0] += 1
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
    out = {}
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(ln for ln in fh if not ln.startswith("#")):
            try:
                if int(r["detected"]) != 1 or (int(r["quality"]) & MASK):
                    continue
                out.setdefault(r["band"], []).append((float(r["bjd"]) - 2457000.0, float(r["mag"])))
            except (ValueError, KeyError):
                continue
    return {b: (np.array([x[0] for x in v]), np.array([x[1] for x in v])) for b, v in out.items()}


def fold(t, m, P, t0, half):
    """Depth of the box at phase 0 (t0 given) or of the deepest box (scan), against the other windows."""
    if t0 is None or not np.isfinite(t0):
        mode = "scan"
        t0 = t.min()
    else:
        mode = "t0"
    ph = np.remainder((t - t0) / P + 0.5, 1.0) - 0.5
    base = np.median(m)

    def box(c):
        # Phase distance on the circle, so a window near +-0.5 is whole.
        d = np.abs(np.remainder(ph - c + 0.5, 1.0) - 0.5)
        w = d < half
        return (np.median(m[w]) - base if w.sum() >= 5 else np.nan), int(w.sum())

    if mode == "t0":
        centre = 0.0
    else:
        # Scan the box centre at a quarter of its width and take the deepest; a box grid
        # with a fixed origin can straddle an eclipse and dilute it by half.
        grid = np.arange(0.0, 1.0, half / 2) - 0.5
        scan = np.array([box(c)[0] for c in grid])
        if np.isfinite(scan).sum() < 6:
            return dict(mode=mode, n_in=0)
        centre = float(grid[int(np.nanargmax(scan))])
    # The comparison windows tile the circle without overlap, anchored on the chosen one.
    # A window wider than about a twelfth of the period leaves too few of them, so those
    # rows use windows at half spacing (each overlapping its neighbours by half).
    step = 2 * half
    kmax = int(np.floor((0.5 - half) / step))
    if 2 * kmax + 1 < 8:
        step = half
        kmax = int(np.floor((0.5 - half) / step))
    centres = np.remainder(centre + np.arange(-kmax, kmax + 1) * step + 0.5, 1.0) - 0.5
    j = kmax
    res = [box(c) for c in centres]
    depths = np.array([r[0] for r in res])
    counts = np.array([r[1] for r in res])
    ok = np.isfinite(depths)
    if ok.sum() < 6:
        return dict(mode=mode, n_in=0)
    sep = np.abs(np.remainder(centres - centres[j] + 0.5, 1.0) - 0.5)
    others = depths[ok & (sep > 2.5 * half)]
    if len(others) < 4 or not np.isfinite(depths[j]):
        return dict(mode=mode, n_in=int(counts[j]))
    sd = float(np.std(others))
    return dict(mode=mode, n_in=int(counts[j]), phase=float(centres[j]), depth_mmag=1000 * float(depths[j]),
                others_mean_mmag=1000 * float(np.mean(others)), others_sd_mmag=1000 * sd,
                sigma=(float(depths[j]) - float(np.mean(others))) / sd if sd > 0 else np.nan,
                deeper_than=int((others < depths[j]).sum()), n_windows=int(len(others)))


FIELDS = ["row_id", "tic", "source", "star_id", "asassn_name", "sep_arcsec", "asassn_mag", "band", "n_epochs", "span_yr",
          "scatter_mmag", "mode", "half_phase", "n_in", "phase", "depth_mmag", "depth_ppt", "tess_depth_ppt", "others_mean_mmag",
          "others_sd_mmag", "sigma", "deeper_than", "n_windows", "note"]


def main():
    a = sys.argv[1:]
    rows_path, out_path = a[0], a[1]
    neigh = "--neighbours" in a
    budget = int(a[a.index("--budget") + 1]) if "--budget" in a else 450
    os.makedirs(os.path.join(CACHE, "cones"), exist_ok=True)
    done = set()
    if os.path.exists(out_path):
        with open(out_path, encoding="utf-8") as fh:
            done = {(r["row_id"], r["source"]) for r in csv.DictReader(fh)}
    new = not os.path.exists(out_path)
    with open(rows_path, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    out = open(out_path, "a", newline="", encoding="utf-8")
    w = csv.DictWriter(out, fieldnames=FIELDS)
    if new:
        w.writeheader()

    def emit(**kw):
        rec = {k: "" for k in FIELDS}
        rec.update({k: (f"{v:.4g}" if isinstance(v, float) else v) for k, v in kw.items()})
        w.writerow(rec)
        out.flush()

    for r in rows:
        rid, tic = r["row_id"], r["tic"]
        if (rid, "target") in done and (not neigh or (rid, "neighbour") in done):
            continue
        P = float(r["eclipse_period_d"])
        t0 = float(r["t0_btjd"]) if r.get("t0_btjd") else None
        dur_h = float(r["primary_duration_h"]) if r.get("primary_duration_h") else 0.05 * P * 24
        half = 0.5 * dur_h / 24 / P
        tdepth = float(r["tess_primary_depth_ppt"]) if r.get("tess_primary_depth_ppt") else np.nan
        ra, dec = float(r["ra_deg"]), float(r["dec_deg"])
        print(f"{rid} TIC {tic} P {P:.5f} t0 {t0} half {half:.4f}", flush=True)
        try:
            srcs = get_cone(tic, ra, dec)
        except Exception as exc:
            emit(row_id=rid, tic=tic, source="target", note=f"cone failed: {exc}")
            continue
        target = srcs[0] if srcs and float(srcs[0].get("sep_arcsec", 99)) < 3 else None
        jobs = []
        if (rid, "target") not in done:
            jobs.append(("target", target))
        if neigh and (rid, "neighbour") not in done:
            jobs += [("neighbour", s) for s in srcs if s is not target]
        for kind, s in jobs:
            try:
                if s is None:
                    data = get_lc(gaia_dr3=r["gaia_dr3_source_id"], budget=budget)
                    sid, name, sep, mag = "", "by Gaia id", "", ""
                else:
                    data = get_lc(star_id=s["star_id"], budget=budget)
                    sid, name, sep, mag = s["star_id"], s.get("name", ""), float(s["sep_arcsec"]), s.get("mag", "")
            except RuntimeError:
                print("download budget reached; stopping", flush=True)
                out.close()
                return
            except Exception as exc:
                emit(row_id=rid, tic=tic, source=kind, note=f"lc failed: {exc}")
                continue
            if not data:
                emit(row_id=rid, tic=tic, source=kind, star_id=sid, asassn_name=name, sep_arcsec=sep, asassn_mag=mag, note="no good epochs")
            for band, (t, m) in sorted(data.items()):
                if len(t) < 100:
                    emit(row_id=rid, tic=tic, source=kind, star_id=sid, asassn_name=name, sep_arcsec=sep, asassn_mag=mag, band=band, n_epochs=len(t), note="under 100 epochs")
                    continue
                f = fold(t, m, P, t0, half)
                emit(row_id=rid, tic=tic, source=kind, star_id=sid, asassn_name=name, sep_arcsec=sep, asassn_mag=mag, band=band,
                     n_epochs=len(t), span_yr=(t.max() - t.min()) / 365.25, scatter_mmag=1000 * float(np.std(m)), half_phase=half,
                     tess_depth_ppt=tdepth, depth_ppt=0.9210 * f["depth_mmag"] if "depth_mmag" in f else "", **f)
                if "sigma" in f:
                    print(f"   {kind:9} {name} {band}: {len(t)} ep, {f['mode']} depth {f['depth_mmag']:+.1f} mmag, {f['sigma']:+.1f} sigma, deeper than {f['deeper_than']}/{f['n_windows']}", flush=True)
    out.close()
    print(f"downloads this run: {_downloads[0]}")


if __name__ == "__main__":
    main()
