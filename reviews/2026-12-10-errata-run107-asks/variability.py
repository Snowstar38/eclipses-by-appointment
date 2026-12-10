r"""Is a run of faint Gaia transits an eclipse or the star's own wandering?

    python variability.py <source_id.csv> [--t0 B --p P] [--phase0 p] [--half d]

Groups the epoch photometry into nights (transits within 1 day of each other),
prints each night's mean deviation from the overall median in millimagnitudes,
and marks the nights the ephemeris puts in eclipse. A star whose deepest nights
are the predicted ones is eclipsing; a star with equally faint nights at random
phases is variable, and the phase fold was measuring that.
"""
import csv, math, statistics, sys

a = sys.argv[1:]
PATH = a[0]
T0 = float(a[a.index("--t0") + 1]) if "--t0" in a else None
P = float(a[a.index("--p") + 1]) if "--p" in a else None
PHASE0 = float(a[a.index("--phase0") + 1]) if "--phase0" in a else 0.0
HALF = float(a[a.index("--half") + 1]) if "--half" in a else 1.0

rows = []
for r in csv.DictReader(open(PATH)):
    if r["g_obs_time"] and r["g_mag"]:
        rows.append((float(r["g_obs_time"]) - 1802.5, float(r["g_mag"])))
rows.sort()
med = statistics.median(m for _, m in rows)

nights, cur = [], [rows[0]]
for t, m in rows[1:]:
    if t - cur[-1][0] <= 1.0:
        cur.append((t, m))
    else:
        nights.append(cur); cur = [(t, m)]
nights.append(cur)

out = []
for n in nights:
    dev = [(m - med) * 1000 for _, m in n]
    mid = statistics.fmean(t for t, _ in n)
    ph = (((mid - T0) / P - PHASE0 + 0.5) % 1.0 - 0.5) if T0 else None
    out.append((statistics.fmean(dev), mid, len(n), ph, max(dev)))

print(f"{len(rows)} transits in {len(nights)} nights; median G {med:.4f}")
print("faintest nights first (positive = fainter than median):")
print("  %-10s %-5s %-9s %-9s %-8s %s" % ("BTJD", "n", "mean mmag", "max mmag", "phase", "in eclipse?"))
for mean, mid, n, ph, mx in sorted(out, reverse=True)[:14]:
    tag = ""
    if ph is not None:
        tag = "YES" if abs(ph) <= HALF / P else ""
    print("  %-10.3f %-5d %+9.1f %+9.1f %-8s %s"
          % (mid, n, mean, mx, f"{ph:+.4f}" if ph is not None else "-", tag))

if T0:
    ecl = [o for o in out if abs(o[3]) <= HALF / P]
    oth = [o for o in out if abs(o[3]) > HALF / P]
    print(f"\n  {len(ecl)} night(s) in the predicted window, {len(oth)} outside")
    if ecl and oth:
        devs = sorted((o[0] for o in oth), reverse=True)
        for o in sorted(ecl, reverse=True):
            rank = sum(1 for d in devs if d >= o[0])
            print("    night %.3f at %+.1f mmag: %d of %d out-of-eclipse nights are as faint"
                  % (o[1], o[0], rank, len(oth)))
        print("    out-of-eclipse night-to-night sd %.1f mmag; faintest %+.1f"
              % (statistics.stdev(o[0] for o in oth), devs[0]))
