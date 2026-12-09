"""Eclipses (and one predicted absence) that the catalogue's models put in TESS's sectors 111-113 window,
registered before those sectors are public. For each: whether tess-point puts the star on a CCD in
sector 111, 112 or 113, and which sector the time falls in (sector 110's first full-frame image on
2026-10-31 and 27.3 d per sector; times near a sector boundary are marked). Times are geocentric UTC
from each source file; BTJD here is JD(UTC) - 2457000 + 69.184 s, without the barycentric term
(up to +-8.3 min). Coordinates from overview/systems.csv where the star is a catalogue row, else from
s111-s112-coords.csv (copied from the review files named in it). TIC 220635855 has no position in the
repository's tables; errata's intersection with TESS's orbit table (README, its entry) puts its transit in
sector 111 and its occultation in sector 112. Run from the repository root.

    python reviews/duet-findings/paper-text/s111_s112_appointments.py
"""
import os, datetime as dt
import pandas as pd
from tess_stars2px import tess_stars2px_function_entry as t2p

HERE = os.path.dirname(os.path.abspath(__file__))
COORD = {r.tic: (r.ra, r.dec) for r in pd.read_csv(os.path.join(HERE, 's111-s112-coords.csv')).itertuples()}
S110 = dt.datetime(2026, 10, 31)
a = pd.read_csv(os.path.join(HERE, 's111-s112-appointments.csv'))
sysd = pd.read_csv('overview/systems.csv')
cache = {}
rows = []
for r in a.itertuples():
    t = dt.datetime.strptime(r.utc, '%Y-%m-%d %H:%M') if ' ' in r.utc else dt.datetime.strptime(r.utc + ' 12:00', '%Y-%m-%d %H:%M')
    jd = 2440587.5 + (t - dt.datetime(1970, 1, 1)).total_seconds() / 86400
    btjd = jd - 2457000 + 69.184 / 86400
    x = 110 + (t - S110).total_seconds() / 86400 / 27.3
    sec = int(x); edge = min(x - sec, sec + 1 - x) * 27.3 < 1.0
    if r.tic not in cache:
        row = sysd[sysd.tic == r.tic]
        if len(row):
            ra, dec = row.ra_deg.iloc[0], row.dec_deg.iloc[0]
        else:
            ra, dec = COORD.get(r.tic, (None, None))
        cache[r.tic] = sorted({int(s) for s in t2p(int(r.tic), ra, dec)[3] if 111 <= s <= 113}) if ra is not None else None
    on = cache[r.tic]
    cov = 'no position here' if on is None else ('observed' if sec in on else 'not observed in s%d' % sec)
    rows.append((r.label, r.tic, r.event, r.utc, round(btjd, 3), sec, edge, ','.join(map(str, on)) if on else '', cov, r.prediction, r.source))
    print('%-16s TIC %-10d %-22s %s UTC (BTJD %.2f) s%d%s  tess-point s111-113: %-12s -> %s'
          % (r.label, r.tic, r.event, r.utc, btjd, sec, ' (near a boundary)' if edge else '',
             ','.join(map(str, on)) if on else ('-' if on is not None else '?'), cov))

n = sum(1 for x in rows if x[8] == 'observed')
print('\n%d of %d predictions fall in a sector that observes the star; %d of %d stars are observed in sector 111, 112 or 113'
      % (n, len(rows), sum(1 for t, v in cache.items() if v), len(cache)))
