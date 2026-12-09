"""Which TESS sector, if any, covers the next outer-conjunction windows of R1000, R1608, R969 and R776
(the tertiaries whose orbits cross their pair's line of sight; dates from triples/outer_conjunctions.py).
Sector dates: sector 110's first full-frame image (2026-10-31 on MAST's bucket) and 27.3 d per sector
(sectors 108 to 110 span 54 d). Pointings: tess-point through sector 134. Run from the repository root.

    python reviews/duet-findings/triples/outer_window_sectors.py
"""
import datetime as dt
import pandas as pd
from tess_stars2px import tess_stars2px_function_entry as t2p

S110 = dt.date(2026, 10, 31)
WINDOWS = {'R1000': dt.date(2027, 9, 12), 'R1608': dt.date(2027, 9, 18), 'R969': dt.date(2028, 10, 17), 'R776': dt.date(2027, 2, 27)}
sysd = pd.read_csv('overview/systems.csv')
for r, d in WINDOWS.items():
    row = sysd[sysd.review_id == r].iloc[0]
    out = t2p(int(row.tic), row.ra_deg, row.dec_deg)
    secs = sorted({int(x) for x in out[3] if x >= 100})
    near = 110 + (d - S110).days / 27.3
    on = [s for s in secs if abs(s + 0.5 - near) <= 0.5]
    print('%-5s TIC %-10d window %s, in sector %.0f; TESS sectors >= 100 on the star: %s -> %s'
          % (r, row.tic, d, int(near), ', '.join(map(str, secs)) or 'none',
             'covered' if on else 'not covered'))
