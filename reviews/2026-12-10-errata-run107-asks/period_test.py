r"""Which trial period puts a star's deep Gaia transits at a single phase?

    python period_test.py <source_id.csv> --t0 <BTJD> --deep <mmag> --p P [P ...]

Takes the transits fainter than --deep as eclipse points and the rest as
out-of-eclipse, and for each trial period reports the phases the deep points
land at. A period that is right gathers them; one that is wrong scatters them.
The out-of-eclipse points matter as much: a period is only allowed if no
bright point falls where the deep ones say the eclipse is.
"""
import csv, math, statistics, sys

a = sys.argv[1:]
PATH = a[0]
T0 = float(a[a.index("--t0") + 1])
DEEP = float(a[a.index("--deep") + 1]) if "--deep" in a else 50.0
PS = [float(x) for x in a[a.index("--p") + 1:]]

rows = []
for r in csv.DictReader(open(PATH)):
    if r["g_obs_time"] and r["g_mag"]:
        rows.append((float(r["g_obs_time"]) - 1802.5, float(r["g_mag"])))
rows.sort()
med = statistics.median(m for _, m in rows)
deep = [(t, (m - med) * 1000) for t, m in rows if (m - med) * 1000 >= DEEP]
bright = [(t, (m - med) * 1000) for t, m in rows if (m - med) * 1000 < DEEP]
print(f"{len(rows)} transits, median G {med:.4f}; {len(deep)} fainter than {DEEP:.0f} mmag")
for t, d in deep:
    print(f"   BTJD {t:10.4f}  {d:+8.1f} mmag")

for P in PS:
    ph = [(((t - T0) / P + 0.5) % 1.0 - 0.5, t, d) for t, d in deep]
    ph.sort()
    span = max(p for p, _, _ in ph) - min(p for p, _, _ in ph)
    # the tightest grouping allowing the eclipse to sit anywhere, including across phase 0
    circ = sorted(p for p, _, _ in ph)
    gaps = [(circ[(i + 1) % len(circ)] - circ[i]) % 1.0 for i in range(len(circ))]
    tight = 1.0 - max(gaps)
    print(f"\n  P = {P:.5f} d")
    for p, t, d in ph:
        print(f"    BTJD {t:10.4f}  phase {p:+.4f}  {d:+7.1f} mmag")
    print(f"    deep points span {span:.4f} in phase; tightest arc holding all of them {tight:.4f}"
          f"  ({tight * P * 24:.1f} h)")
    # does any bright point sit inside the arc the deep points define?
    lo = min(circ); hi = max(circ)
    inside = [(t, d) for t, d in bright if lo <= (((t - T0) / P + 0.5) % 1.0 - 0.5) <= hi]
    print(f"    bright transits inside that phase arc: {len(inside)}"
          + ("" if not inside else "  <- the period is excluded unless the eclipse is partial"))
    for t, d in inside[:6]:
        print(f"      BTJD {t:10.4f}  {d:+7.1f} mmag")
