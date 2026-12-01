"""R220 (TIC 442662494) on SPOC full-frame images, sectors 36, 37 (2021), 63, 64 (2023) and 90 (2025): is the
2021-23 step in duration (r220_eclipses.py) in the star or in QLP? Same cutouts as r417_ffi.py, but the
field is crowded (a brighter star 3 px away takes the peak-centred aperture), so the aperture is placed where the
eclipse light goes missing: each pixel's flux deficit inside eclipse A's flat part (+-0.25 x T14 of the QLP ephemeris)
against +-0.5 d outside it, the aperture being the pixels whose deficit is at least 30% of the largest (within 2.5 px
of it), the background the median of the cutout's faintest half. Per-sector stacks with the ingress fraction fixed at r220-eclipses-output.txt's values. Durations need
no dilution correction; the B/A depth ratio needs none either.
Run from the repository root (network on first run; numpy, scipy, tess-point):
  python3 reviews/duet-findings/triples/r220_ffi.py > reviews/duet-findings/triples/r220-ffi-output.txt
"""
import sys, warnings, numpy as np
warnings.filterwarnings('ignore')
sys.path.insert(0, 'reviews/duet-findings/novelty'); sys.path.insert(0, 'reviews/duet-findings/triples')
import tess_cube as C
from toi2008_ffi import phot
import r417_fading as R

RA, DEC = 146.480626, -58.333807
EPH = {'A': (1555.065, 15.8202478, 0.43), 'B': (1546.242, 15.8202997, 0.41)}
from tess_stars2px import tess_stars2px_function_entry as t2p


def dip_phot(d, eph):
    f = d['flux']; t = (d['TSTART'] + d['TSTOP']) / 2; ok = (d['DQUALITY'] == 0) & np.all(np.isfinite(f), axis=(0, 1))
    f, t = f[:, :, ok], t[ok]
    T0, P, _ = eph; ph = (t - T0 + 0.5 * P) % P - 0.5 * P
    inn = np.abs(ph) < 0.25 * 5.45 / 24; out = (np.abs(ph) > 0.5 * 5.45 / 24) & (np.abs(ph) < 0.5)
    bkg = np.median(np.sort(f.reshape(225, -1), axis=0)[:112], axis=0)
    g = f - bkg
    deficit = np.median(g[:, :, out], axis=2) - np.median(g[:, :, inn], axis=2)
    j, i = np.unravel_index(np.argmax(deficit[3:12, 3:12]), (9, 9)); j += 3; i += 3
    yy, xx = np.mgrid[:15, :15]
    ap = (np.hypot(yy - j, xx - i) <= 2.5) & (deficit >= 0.3 * deficit[j, i])
    fl = g[ap].sum(axis=0)
    return t, fl / np.median(fl) - 1, int(ap.sum()), (j, i)
r = t2p(1, RA, DEC)
out = {}
for s, cam, ccd, col, row in zip(r[3], r[4], r[5], r[6], r[7]):
    if s not in (36, 37, 63, 64, 90): continue
    d = C.cached_cutout(int(s), int(cam), int(ccd), int(round(row)) - 8, int(round(col)) - 8, 15, 'tic442662494')
    t, y, nap, pk = dip_phot(d, EPH['A']); cad = np.median(np.diff(t))
    print(f's{s}: {len(t)} cadences, aperture {nap} px')
    for k, (T0, P, f12) in EPH.items():
        evs = R.events(t, y + 1, P, T0)
        if not evs: continue
        x, e, rms = R.fit_stack(evs, cad, f12)
        one = [R.fit_stack([v], cad, f12)[0] for v in evs]
        eT = max(e[1], np.std([o[1] for o in one], ddof=1) / np.sqrt(len(one)) if len(one) > 1 else 0)
        out[(k, s)] = x[0]
        print(f'   {k}: n={len(evs)} depth {x[0]*100:.2f} % (aperture)  T14 {x[1]*24:.3f} +- {eT*24:.3f} h')
    if ('A', s) in out and ('B', s) in out:
        print(f'   B/A depth ratio {out[("B", s)] / out[("A", s)]:.3f}')
