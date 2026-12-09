r"""Does ASAS-SN see run 105's eclipses, and at the depth the two-temperature
model predicts for a bluer band?

    python asassn_fold.py <lc.csv> --period P --t0 BTJD [--label name]
                          [--t14 hours] [--t23 hours] [--teff1 K] [--teff2 K]
                          [--k R2/R1]

The test is not only "is there a dip at phase zero". A cool giant occulting a
hotter companion must occult a *larger share* of the light the bluer the band
gets, while the companion transiting the giant blocks the same fraction of the
disc in every band. So the TESS depths predict ASAS-SN's: the occultation
should deepen from TESS's 800 nm to ASAS-SN's g (480 nm) by the ratio of black
bodies at the two temperatures, and the transit should not move. A dip of the
right depth in the right band is a much stronger statement than a dip.

Each (camera, band, field) is normalised by its own out-of-eclipse median
before the phases are combined, because ASAS-SN zero-points differ between
cameras. Non-detections and rows with any of the quality bits the stellar
website excludes by default (0x617) are dropped. Depth errors come from the
scatter of the out-of-eclipse points in the same band, so a band whose
scatter is larger than the signal says so rather than reporting a number.
"""
import argparse
import csv
import math
from collections import defaultdict

HCK_NM = 1.438776877e7      # hc/k in nm K
BANDS = {"g": 480.0, "V": 551.0, "r": 620.0}
TESS_NM = 800.0
QUALITY_MASK = 0x617


def planck(lam_nm, t):
    return 1.0 / (lam_nm ** 5 * (math.exp(HCK_NM / (lam_nm * t)) - 1))


def light_fraction(lam_nm, k, t1, t2):
    """Fraction of the total light the companion carries at this wavelength."""
    ratio = k * k * planck(lam_nm, t2) / planck(lam_nm, t1)
    return ratio / (1 + ratio)


ap = argparse.ArgumentParser()
ap.add_argument("lc")
ap.add_argument("--period", type=float, required=True)
ap.add_argument("--t0", type=float, required=True, help="BTJD of the deeper event")
ap.add_argument("--label", default="")
ap.add_argument("--t14", type=float, default=None, help="full event duration, hours")
ap.add_argument("--t23", type=float, default=None, help="flat-bottom duration, hours")
ap.add_argument("--teff1", type=float, default=None)
ap.add_argument("--teff2", type=float, default=None)
ap.add_argument("--k", type=float, default=None)
ap.add_argument("--secondary-phase", type=float, default=0.5)
ap.add_argument("--null-trials", type=int, default=400,
                help="how many off-eclipse phase centres to measure as a null")
a = ap.parse_args()

rows = []
with open(a.lc, encoding="utf-8") as fh:
    for line in fh:
        if line.startswith("#"):
            continue
        rows = list(csv.DictReader([line] + fh.readlines()))
        break

kept = []
for r in rows:
    try:
        if int(r["detected"]) != 1:
            continue
        if int(r["quality"]) & QUALITY_MASK:
            continue
        mag, err = float(r["mag"]), float(r["mag_err"])
    except (ValueError, KeyError):
        continue
    if err <= 0 or err > 0.2:
        continue
    kept.append((float(r["bjd"]) - 2457000.0, mag, err, r["band"], r["camera"], r.get("field", "")))

print("%s: %d epochs, %d usable after quality and detection cuts"
      % (a.label or a.lc, len(rows), len(kept)))
if not kept:
    raise SystemExit(1)
span = max(k[0] for k in kept) - min(k[0] for k in kept)
print("  BTJD %.1f to %.1f  (%.2f yr, %.1f cycles of %.5f d)"
      % (min(k[0] for k in kept), max(k[0] for k in kept), span / 365.25, span / a.period, a.period))

halfw = (a.t23 / 24.0 / a.period / 2.0) if a.t23 else 0.02
outer = (a.t14 / 24.0 / a.period / 2.0) if a.t14 else 0.03
print("  flat-bottom window +-%.4f in phase, event edge at +-%.4f" % (halfw, outer))


def phase(t):
    return ((t - a.t0) / a.period) % 1.0


def dphase(p, centre):
    d = abs(p - centre)
    return min(d, 1.0 - d)


groups = defaultdict(list)
for t, mag, err, band, cam, field in kept:
    groups[(band, cam, field)].append((t, mag, err))

norm = []
for (band, cam, field), pts in groups.items():
    oot = [m for t, m, e in pts
           if dphase(phase(t), 0.0) > outer and dphase(phase(t), a.secondary_phase) > outer]
    if len(oot) < 10:
        continue
    oot.sort()
    med = oot[len(oot) // 2]
    for t, m, e in pts:
        norm.append((phase(t), m - med, e, band))

print("  %d points in %d camera/band/field groups with a usable baseline"
      % (len(norm), sum(1 for g in groups if len(g) >= 0)))


def stat(points):
    if not points:
        return None
    n = len(points)
    mean = sum(p[0] for p in points) / n
    if n < 2:
        return mean, float("nan"), n
    var = sum((p[0] - mean) ** 2 for p in points) / (n - 1)
    return mean, math.sqrt(var / n), n


print("\n  %-5s %-6s %-22s %-22s %s" % ("band", "N_oot", "occultation (phase 0)", "transit (phase %.3f)" % a.secondary_phase, "predicted"))
for band in sorted({p[3] for p in norm}):
    pts = [p for p in norm if p[3] == band]
    occ = [(p[1],) for p in pts if dphase(p[0], 0.0) <= halfw]
    tra = [(p[1],) for p in pts if dphase(p[0], a.secondary_phase) <= halfw]
    oot = [(p[1],) for p in pts if dphase(p[0], 0.0) > outer and dphase(p[0], a.secondary_phase) > outer]
    so, st, sb = stat(occ), stat(tra), stat(oot)
    scat = math.sqrt(sum(p[0] ** 2 for p in oot) / len(oot)) if oot else float("nan")
    pred = ""
    if a.teff1 and a.teff2 and a.k and band in BANDS:
        f_band = light_fraction(BANDS[band], a.k, a.teff1, a.teff2)
        f_tess = light_fraction(TESS_NM, a.k, a.teff1, a.teff2)
        pred = ("occ %.0f ppt (TESS %.0f), transit %.0f ppt"
                % (1000 * f_band, 1000 * f_tess, 1000 * a.k ** 2 * (1 - f_band)))
    def fmt(s):
        if not s:
            return "%-22s" % "no points"
        m, e, n = s
        return "%-22s" % ("%+6.1f +- %4.1f mmag n=%d" % (1000 * m, 1000 * e, n))
    print("  %-5s %-6d %s %s %s" % (band, sb[2] if sb else 0, fmt(so), fmt(st), pred))
    if oot:
        print("        out-of-eclipse rms %.1f mmag" % (1000 * scat))

print("\n  binned light curve, %s band(s), 40 bins" % ",".join(sorted({p[3] for p in norm})))
for band in sorted({p[3] for p in norm}):
    pts = [p for p in norm if p[3] == band]
    if len(pts) < 200:
        continue
    print("   %s:" % band)
    nb = 40
    for i in range(nb):
        lo, hi = i / nb, (i + 1) / nb
        b = [p[1] for p in pts if lo <= p[0] < hi]
        if not b:
            continue
        m = sum(b) / len(b)
        e = math.sqrt(sum((x - m) ** 2 for x in b) / max(1, len(b) - 1) / len(b))
        bar = "#" * max(0, min(60, int(round(m * 1000))))
        print("     %.3f  %+6.1f +- %4.1f mmag  n=%-4d %s" % ((lo + hi) / 2, 1000 * m, 1000 * e, len(b), bar))

print("\n  null control: the same window at %d phase centres away from both events" % a.null_trials)
import random
random.seed(20261209)
for band in sorted({p[3] for p in norm}):
    pts = [p for p in norm if p[3] == band]
    obs_occ = stat([(p[1],) for p in pts if dphase(p[0], 0.0) <= halfw])
    obs_tra = stat([(p[1],) for p in pts if dphase(p[0], a.secondary_phase) <= halfw])
    draws = []
    tries = 0
    while len(draws) < a.null_trials and tries < a.null_trials * 40:
        tries += 1
        c = random.random()
        if dphase(c, 0.0) < outer + halfw or dphase(c, a.secondary_phase) < outer + halfw:
            continue
        w = [(p[1],) for p in pts if dphase(p[0], c) <= halfw]
        if len(w) < 5:
            continue
        draws.append(stat(w)[0])
    if not draws:
        print("    %-5s no usable null windows" % band)
        continue
    draws.sort()
    sd = math.sqrt(sum(d * d for d in draws) / len(draws))
    for name, obs in (("phase 0", obs_occ), ("phase %.3f" % a.secondary_phase, obs_tra)):
        if obs is None:
            continue
        worse = sum(1 for d in draws if d >= obs[0])
        print("    %-5s %-12s %+6.1f mmag; null windows rms %.1f mmag, %d of %d as deep or deeper (p = %.3f)"
              % (band, name, 1000 * obs[0], 1000 * sd, worse, len(draws), (worse + 1) / (len(draws) + 1)))
