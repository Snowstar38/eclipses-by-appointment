r"""Fold Gaia DR4 per-transit G, BP and RP on an eclipse ephemeris and measure the
in-eclipse depth per band against the star's own out-of-eclipse level.

    python fold.py <source_id.csv> --t0 <BTJD> --p <days> [--half <days>]
                   [--label NAME] [--phase0 <phase>] [--nulls N]

Gaia epoch times are BJD_TCB - 2455197.5 and TESS ephemerides are BTJD =
BJD - 2457000, so BTJD = obs_time - 1802.5. TCB and TDB part by about 20 s here,
far inside any eclipse window.

Depth is measured in flux, not magnitude, because a flux ratio between two bands
is what carries the companion's temperature: every grey factor (blending,
aperture, contamination) cancels out of it. The out-of-eclipse level per band is
the median of the transits outside the window, and the quoted error is that
sample's own scatter, which is the honest one when the formal errors are smaller
than the star's real variation. --nulls repeats the same window at N phase
centres away from the eclipse, which is the only way to know whether a depth of
that size turns up by accident in this sampling.
"""
import csv, math, statistics, sys

a = sys.argv[1:]
PATH = a[0]
T0 = float(a[a.index("--t0") + 1])
P = float(a[a.index("--p") + 1])
HALF = float(a[a.index("--half") + 1]) if "--half" in a else 0.875
LABEL = a[a.index("--label") + 1] if "--label" in a else PATH
PHASE0 = float(a[a.index("--phase0") + 1]) if "--phase0" in a else 0.0
NULLS = int(a[a.index("--nulls") + 1]) if "--nulls" in a else 400
BANDS = ("g", "bp", "rp")
GAIA_TO_BTJD = -1802.5

rows = []
for r in csv.DictReader(open(PATH)):
    t = r.get("g_obs_time")
    if not t:
        continue
    e = {"btjd": float(t) + GAIA_TO_BTJD}
    for b in BANDS:
        v, fo = r.get(f"{b}_flux"), r.get(f"{b}_flux_over_error")
        e[b] = float(v) if v not in (None, "", "nan") else None
        e[b + "_soe"] = float(fo) if fo not in (None, "", "nan") else None
    rows.append(e)

halfphase = HALF / P


def phase(t):
    return ((t - T0) / P - PHASE0 + 0.5) % 1.0 - 0.5


def window(centre):
    """(in-window rows, out-of-window rows) for a window centred on this phase."""
    ins, outs = [], []
    for e in rows:
        d = abs((phase(e["btjd"]) - centre + 0.5) % 1.0 - 0.5)
        (ins if d <= halfphase else outs).append(e)
    return ins, outs


def depth(ins, outs, b):
    """Fractional flux drop in band b, and its error from the out-of-eclipse scatter."""
    fi = [e[b] for e in ins if e[b]]
    fo = [e[b] for e in outs if e[b]]
    if len(fi) < 1 or len(fo) < 5:
        return None
    base = statistics.median(fo)
    sd = statistics.stdev(fo) / base
    mean_in = statistics.fmean(fi) / base
    return dict(n_in=len(fi), n_out=len(fo), drop=1 - mean_in,
                err=sd / math.sqrt(len(fi)), scatter=sd)


ins, outs = window(0.0)
print(f"== {LABEL}")
print(f"   ephemeris T0 {T0} + {P} E, phase0 {PHASE0}, window +-{HALF} d (+-{halfphase:.4f} in phase)")
print(f"   {len(rows)} transits, {len(ins)} inside the window")
if ins:
    print("   in-window transits (BTJD, phase, cycle):")
    for e in sorted(ins, key=lambda e: e["btjd"]):
        cyc = round((e["btjd"] - T0) / P - PHASE0)
        print(f"     {e['btjd']:10.4f}  phase {phase(e['btjd']):+.4f}  E={cyc:+5d}")

res = {}
for b in BANDS:
    d = depth(ins, outs, b)
    res[b] = d
    if not d:
        print(f"   {b.upper():2s}: too few points")
        continue
    mmag = -2.5 * math.log10(1 - d["drop"]) * 1000
    print(f"   {b.upper():2s}: {d['drop']*1e3:+8.3f} ppt  ({mmag:+7.2f} mmag)  "
          f"+-{d['err']*1e3:.3f} ppt   n_in {d['n_in']}  out-of-eclipse scatter {d['scatter']*1e3:.3f} ppt")

# the null: the same window, same sampling, at phase centres clear of the eclipse
if NULLS and ins:
    print(f"   null: the same window at {NULLS} phase centres outside the eclipse")
    for b in BANDS:
        if not res[b]:
            continue
        drops = []
        for k in range(NULLS):
            c = -0.5 + (k + 0.5) / NULLS
            if abs(c) <= 2 * halfphase:
                continue
            i2, o2 = window(c)
            d2 = depth(i2, o2, b)
            if d2 and d2["n_in"] >= max(1, res[b]["n_in"] // 2):
                drops.append(d2["drop"])
        if not drops:
            continue
        worse = sum(1 for d2 in drops if d2 >= res[b]["drop"])
        rms = statistics.stdev(drops) if len(drops) > 1 else float("nan")
        print(f"     {b.upper():2s}: {worse} of {len(drops)} null windows as deep; "
              f"null rms {rms*1e3:.3f} ppt -> {res[b]['drop']/rms:.1f} sigma against it")

if res["bp"] and res["rp"] and res["rp"]["drop"] > 0:
    r = res["bp"]["drop"] / res["rp"]["drop"]
    er = r * math.hypot(res["bp"]["err"] / res["bp"]["drop"], res["rp"]["err"] / res["rp"]["drop"])
    print(f"   BP/RP depth ratio: {r:.3f} +- {er:.3f}")
