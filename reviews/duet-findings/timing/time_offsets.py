"""Clock model for the house's TESS eclipse times (tests in timing/qlp_barycentre.py and
timing/clock_model_check.py).

QLP FFI light curves claim barycentric TDB times in every sector; the TIME column is not
that in three regimes:
  sectors 100, 101 : the barycentric correction was computed once, at TBJD 4069.5, and that
                     constant written into every cadence. Subtract roemer(t) - roemer(4069.5).
                     Shapes good to about 2 s; the absolute epoch keeps about 15 s of slack.
  sectors >= 102   : no barycentric correction at all. Subtract roemer(t).
  sectors 14, 15   : a barycentric correction for the wrong sky position, different per star.
                     Use the TESS-SPOC re-time of the same star and sector where one exists
                     (timing/s1415-tspoc-times.csv: the per-star mean shift is applied); otherwise
                     fall back to 1.5 times the Roemer delay, which leaves 1.6 min rms against the
                     re-times (timing/clock_model_check.py), so
                     those times also get S1415_FALLBACK_ERR_MIN added in quadrature.
  sector 80        : late by 0-3.4 min, by camera (camera 1 about 0, 2 about 1.5, 3 about 2.6, 4 about 3.3 min);
                     about (203.8 + 0.268 roemer_s) s, rms 20 s (timing/qlp_s80_clock.py).
  sector 85        : on some CCDs the second orbit (BTJD > 3623.4) runs 1.8-2.6 min early; not modelled here,
                     so those times get S85_ERR_MIN added in quadrature (timing/qlp_clock_audit.py).
  Where timing/qlp-cube-clock.csv holds the star-sector (QLP TIME against the full-frame cube's frame times,
  timing/qlp_cube_clock.py), that measurement is used instead in sectors 14, 15, 80, 83 and 85, with
  CUBE_ERR_MIN (s14-15) or nothing added.
  everything else  : barycentric (BTJD); every sector to 98 matches the cube frame times to a few seconds.
SPOC two-minute and TESS-SPOC times are barycentric in every sector; pass spoc=True for them.
correction_min(sector, btjd, ra, dec, tic=None, spoc=False) returns the minutes to subtract;
extra_err_min(sector, tic=None, spoc=False) the timing error to add in quadrature.
"""
import os
import numpy as np
import pandas as pd

FROZEN_BTJD = 4069.5
S1415_FALLBACK_FACTOR = 1.5
S1415_FALLBACK_ERR_MIN = 1.6
S85_ERR_MIN = 1.5
S85_ORBIT2_BTJD = 3623.4
CUBE_SECTORS = (14, 15, 80, 83, 85)
CUBE_ERR_MIN = {14: 0.65, 15: 0.65}
_HERE = os.path.dirname(os.path.abspath(__file__))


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


def _load_tspoc():
    t = pd.read_csv(os.path.join(_HERE, 's1415-tspoc-times.csv'))
    t = t[t.flag == 'ok']
    w = 1 / t.err_s ** 2
    g = t.assign(w=w, ws=w * t.shift_s).groupby([t.tic.astype(str), 'sector'])
    return {k: (v.ws.sum() / v.w.sum()) / 60 for k, v in g}


S1415_SHIFT_MIN = _load_tspoc()


def correction_min(sector, btjd, ra, dec, tic=None, spoc=False):
    sector = np.atleast_1d(np.asarray(sector)); btjd = np.atleast_1d(np.asarray(btjd, float))
    spoc = np.broadcast_to(np.asarray(spoc, bool), sector.shape)
    rm = roemer_min(btjd, ra, dec)
    c = np.where(sector >= 102, rm, 0.0)
    c = np.where((sector == 100) | (sector == 101), rm - roemer_min(FROZEN_BTJD, ra, dec), c)
    for s_ in (14, 15):
        sh = S1415_SHIFT_MIN.get((str(tic), s_)) if tic is not None else None
        c = np.where(sector == s_, -sh if sh is not None else S1415_FALLBACK_FACTOR * rm, c)
    c = np.where(sector == 80, (203.8 + 0.268 * rm * 60) / 60, c)
    if tic is not None:
        for s_ in CUBE_SECTORS:
            m = sector == s_
            if m.any() and (str(tic), s_) in _cube():
                c = np.where(m, _cc.correction_s(_cube(), tic, s_, btjd) / 60, c)
    return np.where(spoc, 0.0, c)


_CUBE = None


def _cube():
    global _CUBE, _cc
    if _CUBE is None:
        import importlib, sys
        sys.path.insert(0, _HERE); _cc = importlib.import_module('qlp_cube_clock') if os.path.exists(os.path.join(_HERE, 'qlp-cube-clock.csv')) else None
        _CUBE = _cc.load() if _cc else {}
    return _CUBE


def extra_err_min(sector, tic=None, spoc=False, btjd=None):
    sector = np.atleast_1d(np.asarray(sector)); sp = np.asarray(spoc, bool)
    fb = np.isin(sector, (14, 15)) & ~sp
    cube = np.zeros(len(sector), bool)
    if tic is not None:
        cube = np.array([int(s) in CUBE_SECTORS and (str(tic), int(s)) in _cube() for s in sector])
        fb &= ~np.array([(str(tic), int(s)) in S1415_SHIFT_MIN for s in sector]) & ~cube
    e = np.where(fb, S1415_FALLBACK_ERR_MIN, 0.0)
    e = np.where(cube & ~sp, [CUBE_ERR_MIN.get(int(s), 0.0) for s in sector], e)
    if btjd is not None:
        e = np.where((sector == 85) & (np.atleast_1d(btjd) > S85_ORBIT2_BTJD) & ~cube & ~sp, S85_ERR_MIN, e)
    return e


def positions():
    pos, rid = {}, {}
    for f in ('overview/systems.csv', 'scientific-review-register.csv', 'accepted-systems.csv'):
        t = pd.read_csv(f)
        t['tic'] = t.tic.astype(str)
        if 'ra_deg' in t:
            pos.update({k: (r, d) for k, r, d in zip(t.tic, t.ra_deg, t.dec_deg) if np.isfinite(r)})
        rid.update(dict(zip(t.tic, t.review_id)))
    return pos, rid
