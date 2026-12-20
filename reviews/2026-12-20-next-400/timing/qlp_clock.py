"""Per-frame QLP clock corrections from the Duet timing analysis.
Use corrected times for measuring eclipses. A separate error allowance enters the linear fits.
"""
from pathlib import Path
from functools import lru_cache
import csv
import numpy as np

HERE=Path(__file__).resolve().parent
FAULTY=(14,15,80,83,85)


def roemer_min(btjd, ra, dec):
    """Sun-geocentre vector dotted with the star's direction, in light-minutes (low-precision solar ephemeris).
    A time that skipped the barycentric correction runs late by this much."""
    n = np.asarray(btjd, float) + 2457000 - 2451545.0
    L = np.radians(280.460 + 0.9856474 * n); g = np.radians(357.528 + 0.9856003 * n)
    lam = L + np.radians(1.915) * np.sin(g) + np.radians(0.020) * np.sin(2 * g)
    R = 1.00014 - 0.01671 * np.cos(g) - 0.00014 * np.cos(2 * g); eps = np.radians(23.439 - 4e-7 * n)
    s = R * np.array([np.cos(lam), np.cos(eps) * np.sin(lam), np.sin(eps) * np.sin(lam)])
    a, d = np.radians(ra), np.radians(dec)
    nv = np.array([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)])
    return 8.3167 * np.tensordot(nv, s, 1)



@lru_cache(maxsize=1)
def table():
    out={}
    with (HERE/'clock-lines.csv').open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            out.setdefault((r['tic'],int(r['sector'])),[]).append(tuple(float(r[k]) for k in
                ('t_from','t_to','tmid_btjd','offset_s','slope_s_per_d')))
    return out


def correct(tic,s,t,ra,dec):
    """BTJD of each cadence given the reported QLP times in one sector."""
    t=np.asarray(t,float)
    if s in FAULTY:
        a,b,tm,delta,slope=np.array(table()[(str(tic),int(s))]).T
        i=np.searchsorted((b[:-1]+a[1:])/2,t)
        return t-(delta[i]+slope[i]*(t-tm[i]))/86400.
    if s<100:return t
    r=roemer_min(t,ra,dec)
    if s<=101:r=r-roemer_min(4069.5,ra,dec)
    return t-r/1440.


def extra_seconds(s):
    return 39 if s in (14,15) else 15 if s>=100 else 0
