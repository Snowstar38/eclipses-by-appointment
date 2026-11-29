"""A144 (TYC 3624-860-1, TIC 200398115), the eclipsing heartbeat: which e and omega fit both eclipses and the tide.

Gaia SB1: e 0.218 +- 0.045, omega 192.7 +- 13.4 deg (reviews/supplement-evidence/A144-source/report.md).
Measured: occultation 0.3625 +- 0.005 in phase after the primary (conjunction A); heartbeat maximum,
taken as periastron, 0.22-0.26 after the primary; the report's tidal fit e 0.27-0.30, omega 207-212 deg.
Run from anywhere: python3 a144_geometry.py   (needs numpy, SciPy). Writes a144-geometry-output.txt here.
"""
import os
import numpy as np
from scipy.optimize import brentq, fsolve

HERE = os.path.dirname(os.path.abspath(__file__))
out = open(os.path.join(HERE, 'a144-geometry-output.txt'), 'w')
say = lambda *a: (print(*a), print(*a, file=out))

def M_of_nu(nu, e):
    E = 2*np.arctan(np.sqrt((1 - e)/(1 + e))*np.tan(nu/2)); return (E - e*np.sin(E)) % (2*np.pi)
def conj(e, w, kind):  # phase after periastron of conjunction A (nu + omega = 90) or B (270); omega the primary's
    return M_of_nu(np.radians((90 if kind == 'A' else 270) - w), e)/(2*np.pi)
def sep(e, w): return (conj(e, w, 'B') - conj(e, w, 'A')) % 1
def peri_after_A(e, w): return (-conj(e, w, 'A')) % 1

e, w = 0.218, 192.7
say(f'Gaia: occultation {sep(e, w):.4f} after the primary, periastron {peri_after_A(e, w):.3f} after it; '
    f'e cos w {e*np.cos(np.radians(w)):+.4f}, e sin w {e*np.sin(np.radians(w)):+.4f}')
rng = np.random.default_rng(2); E_ = rng.normal(e, 0.045, 20000); W_ = rng.normal(w, 13.4, 20000); k = E_ > 0
s = np.array([sep(a, b) for a, b in zip(E_[k], W_[k])]); say(f'  Gaia errors: separation {np.median(s):.4f} +- {s.std():.4f}; measured 0.3625 is {(0.3625 - np.median(s))/s.std():+.2f} sigma')
esw = e*np.sin(np.radians(w))
ec = brentq(lambda c: sep(np.hypot(c, esw), np.degrees(np.arctan2(esw, c))) - 0.3625, -0.5, -0.01)
say(f'  the measured separation with Gaia e sin w gives e cos w {ec:+.4f}')
for ee, ww in ((0.27, 207), (0.30, 212)):
    say(f'tidal fit e {ee} omega {ww}: occultation {sep(ee, ww):.4f} ({(sep(ee, ww) - 0.3625)/0.005:+.1f} sigma of the measured), periastron {peri_after_A(ee, ww):.3f}')
for pa in (0.22, 0.24, 0.26):
    ee, ww = fsolve(lambda p: [sep(p[0], p[1]) - 0.3625, peri_after_A(p[0], p[1]) - pa], [0.25, 200])
    esw2 = ee*np.sin(np.radians(ww)); sesw = np.hypot(np.sin(np.radians(w))*0.045, e*np.cos(np.radians(w))*np.radians(13.4))
    say(f'occultation 0.3625 and periastron {pa:.2f}: e {ee:.3f}, omega {ww % 360:.1f}, e sin w {esw2:+.3f} ({(esw2 - esw)/sesw:+.1f} sigma from Gaia)')
