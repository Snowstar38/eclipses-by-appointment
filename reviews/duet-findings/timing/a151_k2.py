"""A151: the apsidal rate and primary k2 implied by its measured eclipse-interval drift.
Input: the drift of the primary-to-secondary interval from SPOC full-frame-image times in sectors 37-100,
+0.86 +- 0.26 min per year (ffi_apsidal.py, ffi-apsidal-output.txt). The interval's sensitivity to omega is
proportional to e sin(omega), which only Gaia's SB1 gives (e 0.110 +- 0.017, omega 332.7 +- 9.1 deg; the secondary
phase fixes e cos(omega) at 0.098), so the rate is given for e sin(omega) = -0.050 and its +-1 sigma values.
General relativity and the classical tidal term (apsidal_rates.py; M1 1.19, M2 0.66, R2 0.71 as in
apsidal-forecast.csv) then give the k2 that star 1 needs for radii from 1.8 to 2.62 Rsun (the TIC's), and the
smallest radius for which k2 stays below 0.006 and 0.01 at the drift's 2-sigma low end.
Run from the repository root: python3 reviews/duet-findings/timing/a151_k2.py (prints to timing/a151-k2-output.txt)."""
import sys
import numpy as np
sys.path.insert(0, 'reviews/duet-findings/timing')
from apsidal_rates import dw_gr, dw_tide, dinterval_dw
P, M1, M2, R2, ECW = 3.915863, 1.19, 0.66, 0.71, 0.0977
DRIFT, DERR = 0.86, 0.26            # min per year
L = []
for esw in (-0.033, -0.050, -0.067):
    e = np.hypot(ECW, esw); w = np.arctan2(esw, ECW) % (2 * np.pi)
    dI = dinterval_dw(e, w, P, 'A')                       # days per radian
    wd, we = DRIFT / 1440 / dI, DERR / 1440 / abs(dI)     # radians per year
    gr = dw_gr(P, M1, M2, e) * 365.25 / P
    s = (f"e sin(omega) {esw:+.3f}: d(interval)/d(omega) {dI * 1440:.0f} min/rad; omega-dot {np.degrees(wd):.3f} +- {np.degrees(we):.3f} deg/yr "
         f"(U = {360 / np.degrees(wd):.0f} yr), GR {np.degrees(gr):.4f} deg/yr ({gr / wd:.0%}); k2 for R1 =")
    for R1 in (1.8, 2.2, 2.62):
        tk = dw_tide(P, M1, M2, R1, R2, e, 0.001) * 365.25 / P
        s += f" {R1}: {(wd - gr) / tk * 0.001:.4f} +- {we / tk * 0.001:.4f};"
    if esw == -0.050:
        lo = (DRIFT - 2 * DERR) / 1440 / dI
        for kmax in (0.006, 0.01):
            R1 = 1.0
            while dw_tide(P, M1, M2, R1, R2, e, kmax) * 365.25 / P + gr < lo:
                R1 += 0.01
            s += f" R1 >= {R1:.2f} for k2 <= {kmax};"
    L.append(s); print(s)
open('reviews/duet-findings/timing/a151-k2-output.txt', 'w').write('\n'.join(L) + '\n')
