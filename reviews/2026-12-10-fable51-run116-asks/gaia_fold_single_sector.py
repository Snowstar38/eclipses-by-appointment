"""Gaia DR4 G epochs of the single-sector rows folded on the sector period and on the
tabled period, with a period scan between.

    python gaia_fold_single_sector.py > gaia-single-sector.txt

Reads eph.csv (Duet's one-sector-periods rows: review_id, P_tab, P, eP, T0, dur_h),
single_sector_ids.csv (label, DR3 source_id) and ep-single-sector/<source_id>.csv
(the all-bands CDN fetch). Gaia obs_time is BJD_TCB - 2455197.5; BTJD = obs_time - 1802.5.

For each row and each period the G transits inside +-dur/2 of the extrapolated primary
are compared with the rest: depth = median(in) - median(out) in mmag, its error from
the out-of-eclipse scatter (MAD, scaled) over sqrt(n_in), and a null that moves the
same window to 400 phase centres and counts how often the depth is as large. The scan
steps the period across +-60 sector errors and reports the period whose window is
deepest, as Gaia's own estimate with a 2014-2020 arm. Writes gaia-single-sector.csv.
"""
import csv, math, os, statistics

HERE = os.path.dirname(os.path.abspath(__file__))
GAIA_TO_BTJD = -1802.5
NULLS = 400
SCAN_SIGMA, SCAN_STEPS = 60, 1201

eph = {r["review_id"]: r for r in csv.DictReader(open(os.path.join(HERE, "eph.csv")))}
ids = [l.strip().split(",") for l in open(os.path.join(HERE, "single_sector_ids.csv")) if l.strip()]
# Rows whose DR3 id is retired in DR4 have their epoch file under the DR4 id (renumbered.csv).
dr4 = {r["review_id"]: r["dr4_source_id"] for r in csv.DictReader(open(os.path.join(HERE, "renumbered.csv")))}
ids = [(lab, dr4.get(lab, sid)) for lab, sid in ids]


def load(sid):
    out = []
    p = os.path.join(HERE, "ep-single-sector", f"{sid}.csv")
    if not os.path.exists(p):
        return out
    for r in csv.DictReader(open(p)):
        t, m = r.get("g_obs_time"), r.get("g_mag")
        if t and m and m != "nan":
            out.append((float(t) + GAIA_TO_BTJD, float(m)))
    if out:
        med = statistics.median(m for _, m in out)
        out = [(t, m) for t, m in out if abs(m - med) < 0.8]
    return out


def depth(pts, t0, p, half, phase0=0.0):
    """(n_in, depth_mmag, err_mmag) for the window of half-width `half` days at phase0."""
    inn, outn = [], []
    for t, m in pts:
        ph = ((t - t0) / p - phase0 + 0.5) % 1.0 - 0.5
        (inn if abs(ph) * p < half else outn).append(m)
    if len(inn) < 1 or len(outn) < 5:
        return len(inn), None, None
    mo = statistics.median(outn)
    mad = statistics.median(abs(m - mo) for m in outn) * 1.4826
    sig = max(mad, 1e-3) / math.sqrt(len(inn))
    return len(inn), (statistics.median(inn) - mo) * 1e3, sig * 1e3


def faint(pts, k=5.0):
    """Indices of transits fainter than the median by more than k scaled MADs."""
    ms = [m for _, m in pts]
    med = statistics.median(ms)
    mad = max(statistics.median(abs(m - med) for m in ms) * 1.4826, 1e-3)
    return {i for i, (_, m) in enumerate(pts) if m - med > k * mad}


def collected(pts, idx, t0, p, half):
    """How many of the faint transits idx fall inside the window at this period."""
    return sum(1 for i in idx if abs(((pts[i][0] - t0) / p + 0.5) % 1.0 - 0.5) * p < half)


def sumz(pts, t0, p, half):
    """Sum over in-window transits of (m - out median) / out MAD; rewards several deep points and one very deep one alike."""
    inn, outn = [], []
    for t, m in pts:
        ph = ((t - t0) / p + 0.5) % 1.0 - 0.5
        (inn if abs(ph) * p < half else outn).append(m)
    if not inn or len(outn) < 5:
        return -1e9
    mo = statistics.median(outn)
    mad = max(statistics.median(abs(m - mo) for m in outn) * 1.4826, 1e-3)
    return sum((m - mo) / mad for m in inn)


def null_frac(pts, t0, p, half, d):
    hit = tot = 0
    for k in range(NULLS):
        ph0 = 0.5 * (k + 0.5) / NULLS * 2 - 0.5
        if abs(ph0) * p < 2 * half:
            continue
        n, dd, _ = depth(pts, t0, p, half, ph0)
        if dd is None:
            continue
        tot += 1
        hit += dd >= d
    return hit / tot if tot else float("nan")


rows = []
hdr = ("row sid n_G span_d n_faint | P_sector n_in depth err z null faint_in/n_faint | P_tab (same) | "
       "scan_P (sigma from sector, from tabled) depth n_in faint_in/n_faint   [depth in mmag, + is fainter]")
print(hdr)
for lab, sid in ids:
    e = eph[lab]
    pts = load(sid)
    t0, ps, eps, pt = float(e["T0"]), float(e["P"]), float(e["eP"]), float(e["P_tab"])
    half = float(e["dur_h"]) / 48.0
    if not pts:
        print(f"{lab:6s} {sid} no Gaia G epochs")
        rows.append(dict(review_id=lab, source_id=sid, n_G=0))
        continue
    span = max(t for t, _ in pts) - min(t for t, _ in pts)
    res = {}
    for name, p in (("sector", ps), ("tabled", pt)):
        n, d, s = depth(pts, t0, p, half)
        z = d / s if d is not None else float("nan")
        nf = null_frac(pts, t0, p, half, d) if d is not None else float("nan")
        res[name] = (n, d, s, z, nf)
    idx = faint(pts)
    best = (ps, -1e9)
    for k in range(SCAN_STEPS):
        p = ps + (k / (SCAN_STEPS - 1) * 2 - 1) * SCAN_SIGMA * eps
        sz = sumz(pts, t0, p, half)
        if sz > best[1]:
            best = (p, sz)
    bp = best[0]
    nb, db, sb = depth(pts, t0, bp, half)
    col = {name: collected(pts, idx, t0, p, half) for name, p in (("sector", ps), ("tabled", pt), ("scan", bp))}

    def f(name):
        n, d, s, z, nf = res[name]
        return (f"{n:3d} {d:+7.1f} {s:5.1f} {z:+5.1f} {nf:6.3f} {col[name]}/{len(idx)}" if d is not None
                else f"{n:3d}   --                   {col[name]}/{len(idx)}")
    print(f"{lab:6s} {sid} {len(pts):3d} {span:6.0f} {len(idx):2d} | {ps:.6f} {f('sector')} | {pt:.6f} {f('tabled')} | "
          f"{bp:.6f} ({(bp - ps) / eps:+.1f}, {(bp - pt) / eps:+.1f}) {db if db is not None else float('nan'):+.1f} {nb} {col['scan']}/{len(idx)}")
    rows.append(dict(review_id=lab, source_id=sid, n_G=len(pts), span_d=round(span, 1), n_faint=len(idx),
                     P_sector=ps, eP_sector=eps,
                     n_in_sector=res["sector"][0], depth_sector_mmag=res["sector"][1], z_sector=res["sector"][3],
                     null_sector=res["sector"][4], faint_in_sector=col["sector"], P_tab=pt, n_in_tab=res["tabled"][0],
                     depth_tab_mmag=res["tabled"][1], z_tab=res["tabled"][3], null_tab=res["tabled"][4],
                     faint_in_tab=col["tabled"], P_scan=bp, scan_sigma_from_sector=(bp - ps) / eps,
                     scan_sigma_from_tab=(bp - pt) / eps, depth_scan_mmag=db, n_in_scan=nb, faint_in_scan=col["scan"]))

with open(os.path.join(HERE, "gaia-single-sector.csv"), "w", newline="") as fh:
    keys = sorted({k for r in rows for k in r}, key=lambda k: (k != "review_id", k != "source_id", k))
    w = csv.DictWriter(fh, fieldnames=keys)
    w.writeheader()
    for r in rows:
        w.writerow({k: (f"{v:.4f}" if isinstance(v, float) else v) for k, v in r.items()})
