"""R417 (TIC 131731452) in TESS sector 111: the one eclipse B in the frames on MAST's bucket (BTJD 4370.9-4377.7,
camera 4 CCD 2; eclipse A falls before them). Cutouts from the single calibrated full-frame images with
timing/ffi_times.py (tess-point position refined by a centroid, 1.5-px aperture, times moved to the star's
barycentre), then r417_fading.py's trapezoid with B's ingress fraction fixed, as in r417_ffi.py. The aperture differs
from r417_ffi.py's, so only the duration and the time are compared; the depth carries this aperture's dilution.
Run from the repository root (network; numpy, scipy, astropy, tess-point)."""
import sys, numpy as np
sys.argv = sys.argv[:1]
sys.path.insert(0, 'reviews/duet-findings/timing'); sys.path.insert(0, 'reviews/duet-findings/triples')
import ffi_times as F
import r417_fading as R
RA, DEC = 147.781593, -49.199303
T0B, PB, F12B = 1548.61485, 13.0333221, 0.39   # r417_ffi.py
tp = F.t2p(0, RA, DEC); pos = {int(s): (int(c), int(k), cp, rp) for s, c, k, cp, rp in zip(tp[3], tp[4], tp[5], tp[6], tp[7])}
cam, ccd, cp, rp = pos[111]; L = F.listing(111, cam, ccd); lo, hi = F.ftime(L[0]), F.ftime(L[-1])
E = np.arange(np.ceil((lo - T0B) / PB), np.floor((hi - T0B) / PB) + 1)
d = F.cutout('R417', 111, cam, ccd, cp, rp, [(T0B + PB * e - 0.6, T0B + PB * e + 0.6) for e in E], ra=RA, dec=DEC)
t, bc, fl = F.photometry(d); tsc = t - bc; tb = tsc + F.bary(tsc, RA, DEC)
evs = R.events(tb, fl, PB, T0B)
cad = np.median(np.diff(tb))
print(f's111 camera {cam} CCD {ccd}: frames on the bucket BTJD {lo:.2f}-{hi:.2f}; B cycles in range {", ".join(str(int(e)) for e in E)}; '
      f'{len(t)} frames read, {len(evs)} complete event(s)')
for ev in evs:
    x, e, rms = R.fit_stack([ev], cad, F12B)
    print(f'   B at BTJD {ev[1]:.3f}: T14 {24 * x[1]:.3f} +- {24 * e[1]:.3f} h, centre {x[2] * 1440:+.1f} +- {e[2] * 1440:.1f} min from the '
          f'ephemeris, depth {100 * x[0]:.2f} % (this aperture), rms {rms * 1e3:.1f} ppt')
print('   r417_ffi.py: B T14 7.048 +- 0.069 h (s99), 6.925 +- 0.033 h (s110); centre +0.3 (s99), +5.1 min (s110)')
T = []
for ap in (1.0, 1.5, 2.0, 2.6):
    t, bc, fl = F.photometry(d, R=ap); tsc = t - bc; tb = tsc + F.bary(tsc, RA, DEC)
    for f12 in (F12B, None):
        x, e, rms = R.fit_stack(R.events(tb, fl, PB, T0B), cad, f12)
        T.append((ap, f12, 24 * x[1], 24 * e[1], rms))
print('   aperture radius (px), ingress fraction: T14 (h), rms (ppt)')
for ap, f12, t14, et, rms in T:
    print(f'      {ap:.1f}, {"0.39 fixed" if f12 else "free"}: {t14:.3f} +- {et:.3f}, {rms * 1e3:.1f}')
