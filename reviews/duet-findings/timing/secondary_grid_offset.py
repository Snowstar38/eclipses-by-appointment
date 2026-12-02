"""Secondary-eclipse times from timing/ruwe_all_sectors.py carry one constant offset per system.

The pipeline builds the secondary template from data phased on g2, the deepest box on a 321-point grid from phase 0.1
to 0.9 (step 0.0025), and times each secondary as the shift of that template, so every secondary time inherits
(true centre - g2 P), constant within a system and up to about half a grid step (0.00125 P). This prints each timed
system's secondary reference phase (always a grid point) and, for R1678, the offset measured against full-frame-image
times with a symmetric profile centred on each event (triples/r1678-ffi-times.csv; primaries agree to about 2 min).
Run from the repository root:
  python3 reviews/duet-findings/timing/secondary_grid_offset.py > reviews/duet-findings/timing/secondary-grid-offset-output.txt"""
import numpy as np, pandas as pd

print("Secondary reference phase of each system (oc_min = btjd - (T0_kind + P cycle)):")
for f in ('reviews/duet-findings/timing/ruwe-all-sectors-events.csv', 'reviews/duet-findings/triples/orbital-timing-events.csv'):
    e = pd.read_csv(f)
    for rid, g in e.groupby('review_id'):
        p = g[g.kind == 'pri']; s = g[g.kind == 'sec']
        if len(p) < 3 or len(s) < 3: continue
        P, T = np.polyfit(p.cycle, p.btjd - p.oc_min / 1440, 1); _, Ts = np.polyfit(s.cycle, s.btjd - s.oc_min / 1440, 1)
        ph = ((Ts - T) / P) % 1
        print(f"   {rid:6s} {f.split('/')[-1]:32s} phase {ph:.5f}  grid index {(ph - 0.1) / 0.0025:7.3f}  half step {0.00125 * P * 1440:6.1f} min")
ev = pd.read_csv('reviews/duet-findings/triples/orbital-timing-events.csv'); ev = ev[ev.review_id == 'R1678']
ff = pd.read_csv('reviews/duet-findings/triples/r1678-ffi-times.csv'); ff = ff[ff.sector == 19]
v = ff.merge(ev[['kind', 'cycle', 'btjd']], on=['kind', 'cycle'], suffixes=('', '_qlp'))
for k, g in v.groupby('kind'):
    d = (g.btjd - g.btjd_qlp) * 1440
    print(f"R1678 sector 19, full-frame minus pipeline times, {k}: " + ', '.join(f"{x:+.1f}" for x in d) + f" min (mean {d.mean():+.1f})")
