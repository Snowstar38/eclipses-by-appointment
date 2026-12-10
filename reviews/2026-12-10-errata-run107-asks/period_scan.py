r"""Scan trial periods for the one that gathers a star's deep Gaia transits into a
single narrow eclipse and leaves every bright transit outside it.

    python period_scan.py <source_id.csv> --deep <mmag> --lo P --hi P [--step d]
                          [--width hours]

Scores each trial period by the narrowest phase arc that holds every deep
transit, rejecting any period that puts a bright transit inside that arc. With
only a handful of deep epochs many periods fit, so the output is the list of
survivors rather than a single answer, and the aliases are the point.
"""
import csv, statistics, sys

a = sys.argv[1:]
PATH = a[0]
DEEP = float(a[a.index("--deep") + 1]) if "--deep" in a else 50.0
LO = float(a[a.index("--lo") + 1])
HI = float(a[a.index("--hi") + 1])
STEP = float(a[a.index("--step") + 1]) if "--step" in a else 1e-5
WIDTH = float(a[a.index("--width") + 1]) if "--width" in a else 12.0

rows = []
for r in csv.DictReader(open(PATH)):
    if r["g_obs_time"] and r["g_mag"]:
        rows.append((float(r["g_obs_time"]) - 1802.5, float(r["g_mag"])))
med = statistics.median(m for _, m in rows)
deep = [t for t, m in rows if (m - med) * 1000 >= DEEP]
bright = [t for t, m in rows if (m - med) * 1000 < DEEP]
T0 = deep[0]
print(f"{len(deep)} deep transits, {len(bright)} bright; reference epoch BTJD {T0:.4f}")
print(f"scanning {LO}-{HI} d in steps of {STEP} d, eclipse width {WIDTH} h\n")


def arc(ts, P):
    """Narrowest phase arc containing all of ts, as (width, centre)."""
    ph = sorted(((t - T0) / P) % 1.0 for t in ts)
    gaps = [(ph[(i + 1) % len(ph)] - ph[i]) % 1.0 for i in range(len(ph))]
    k = gaps.index(max(gaps))
    return 1.0 - max(gaps), ph[(k + 1) % len(ph)]


best = []
P = LO
n = 0
while P <= HI:
    w, c = arc(deep, P)
    if w * P * 24 <= WIDTH:
        half = max(w / 2, WIDTH / 24 / P / 2)
        bad = sum(1 for t in bright
                  if abs((((t - T0) / P - c - w / 2) + 0.5) % 1.0 - 0.5) <= half)
        if bad == 0:
            best.append((w * P * 24, P, c))
    P += STEP
    n += 1
print(f"{n} trial periods, {len(best)} with every deep point inside {WIDTH} h and no bright point there")
best.sort()
for w, P, c in best[:25]:
    print(f"   P = {P:.5f} d   deep points inside {w:5.2f} h")
if best:
    ps = sorted(p for _, p, _ in best)
    print(f"\n   surviving periods run {min(ps):.5f} to {max(ps):.5f} d")
