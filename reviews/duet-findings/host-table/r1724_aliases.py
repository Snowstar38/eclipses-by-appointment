"""R1724 (TIC 21319108): which periods do its TESS eclipses allow?  Its three good-quality eclipses (s19 deep and
shallow, 4.06 d apart; s73 shallow) allow 1481.24/n d for many n; flagged cadences hold two more eclipses
(s73 deep at BTJD 3303.57, s86 shallow at 3656.15) and a shallow one at the very start of s73 (3285.85).
Run from the repository root:  python3 reviews/duet-findings/host-table/r1724_aliases.py
Print goes to r1724-aliases-output.txt next to this script.

QLP SAP flux of sectors 19, 73 and 86 (MAST's public AWS bucket, via timing/ruwe_all_sectors.py), divided by a 1.5-d
running median. For each trial period P = (3307.631 - 1826.391)/n every predicted deep (from 1822.329) and shallow
(from 1826.391) eclipse with 3+ cadences within +-0.06 d of its centre is scored: present above 15%, flat below 5%,
first with QUALITY = 0 cadences only, then with every cadence. Needs numpy, astropy."""
import os, sys
import numpy as np
from astropy.io import fits
sys.path.insert(0, 'reviews/duet-findings/timing')
from ruwe_all_sectors import keys, load, sector, CACHE

cur = {}
for k in keys(21319108):
    load(k)
    d = fits.open(os.path.join(CACHE, k.split('/')[-1]))[1].data
    t, fl, q = np.array(d['TIME'], float), np.array(d['SAP_FLUX'], float), np.array(d['QUALITY'])
    m = np.isfinite(t) & np.isfinite(fl); t, fl, q = t[m], fl[m], q[m]
    cur[sector(k)] = (t, fl / np.array([np.median(fl[np.abs(t - x) < 0.75]) for x in t]) - 1, q)
A, B, C = 1822.329, 1826.391, 3307.631
for allc in (False, True):
    print(("every cadence" if allc else "QUALITY = 0 cadences") + ": periods with no flat prediction, and the eclipses each predicts")
    for n in range(1, 120):
        P = (C - B) / n
        flat, hits = 0, []
        for s, (t, y, q) in cur.items():
            good = np.ones_like(q, bool) if allc else q == 0
            for ref, lab in ((A, 'deep'), (B, 'shallow')):
                for k in range(int(np.floor((t.min() - ref) / P)) - 1, int(np.ceil((t.max() - ref) / P)) + 2):
                    tc = ref + k * P; core = good & (np.abs(t - tc) < 0.06)
                    if core.sum() < 3: continue
                    dep = -np.median(y[core])
                    if dep > 0.15: hits.append(f"{lab} {tc:.2f} ({dep * 100:.0f}%)")
                    elif dep < 0.05: flat += 1
        if flat == 0 and P > 15:
            print(f"  n = {n:3d}  P = {P:9.4f} d: " + ", ".join(sorted(set(hits), key=lambda v: float(v.split()[1]))))
    print()
t, y, q = cur[86]
m = np.abs(t - 3656.15) < 0.4
print("s86 near 3656.15 (all cadences flagged):", ", ".join(f"{a - 3656.15:+.2f} d {b * 100:+.0f}%" for a, b in zip(t[m][::12], y[m][::12])))
