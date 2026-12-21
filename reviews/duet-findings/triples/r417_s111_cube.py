"""R417 (TIC 131731452) on the sector 110 and 111 full-frame cubes, now that sector 111's cube holds its last frames
(to BTJD 4383.75, 2026 December 9): each eclipse A and B timed and measured one at a time, with r417_ffi.py's cutouts,
aperture and per-sector trapezoid (ingress fraction fixed: A 0.41, B 0.39). Sector 111's A eclipse of 2026 December 8
(BTJD 4383.25) is the one r417_s111.py could not reach in the first week of single frames. Depths carry each sector's
aperture dilution (cameras/CCDs differ), so only durations and times are compared across sectors.
Run from the repository root (network on first run; numpy, scipy, astropy, tess-point):
  python3 reviews/duet-findings/triples/r417_s111_cube.py > reviews/duet-findings/triples/r417-s111-cube-output.txt"""
import sys, numpy as np
sys.path.insert(0, 'reviews/duet-findings/triples'); sys.path.insert(0, 'reviews/duet-findings/novelty')
import r417_ffi as Q
import tess_cube as C
from toi2008_ffi import phot
import r417_fading as R
Q.SECT = (110, 111)
for s, cam, ccd, col, row in Q.positions():
    d = C.cached_cutout(s, cam, ccd, int(round(row)) - 8, int(round(col)) - 8, 15, 'tic131731452')
    t, y, nap, pk = phot(d)
    print(f'sector {s} camera {cam} CCD {ccd}: {len(t)} cadences BTJD {t.min():.2f}-{t.max():.2f}, aperture {nap} px')
    cad = np.median(np.diff(t))
    for k, (T0, P) in Q.EPH.items():
        for v in R.events(t, y + 1, P, T0):
            x, e, rms = R.fit_stack([v], cad, Q.F12[k])
            print(f'   {k} at BTJD {v[1]:.3f}: T14 {24*x[1]:.3f} +- {24*e[1]:.3f} h, centre {x[2]*1440:+.1f} +- {e[2]*1440:.1f} min from the '
                  f'ephemeris, depth {100*x[0]:.2f} % (this aperture), rms {rms*1e3:.1f} ppt')
