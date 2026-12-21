"""A110 (TIC 158544874): does a resolved neighbour dilute its eclipses? The primary depth measured as precession_cube.one
measures it (11 x 11 cube cutout at the cube WCS position, background the median of pixels r >= 3.5 px, per-event line,
exposure-averaged trapezoid with ingress fraction 0.45), with the aperture radius stepped from 0.8 to 3.0 px, in the four
sectors of 2025-26 (90, 99, 100, 111). A neighbour 1 px (21") or more away adds a share of light that grows with the
aperture and makes the depth fall with it; light within about 15" of the star dilutes every aperture alike.
Run from the repository root (network for the cube reads):
  python3 reviews/duet-findings/triples/a110_apertures.py > reviews/duet-findings/triples/a110-apertures-output.txt"""
import os, sys, math
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
for p in (H, os.path.join(H, '..', 'ffi-pixels'), os.path.join(H, '..', 'novelty')): sys.path.insert(0, p)
import ffi_wcs as W, tess_cube as TC, precession_budget as PB, precession_cube as PC
k, tic, (ra, dec), P, T0, T14, f, secs, q = [j for j in PC.targets() if j[0] == 'A110'][0]
RAD = (0.8, 1.2, 1.6, 2.2, 3.0)
print('A110 primary depth (ppt) by aperture radius ' + ', '.join(f'{r} px' for r in RAD))
for s in (90, 99, 100, 111):
    cam, ccd, col, row = W.locate(s, ra, dec)[0]; r0, c0 = int(round(row)) - 5, int(round(col)) - 5
    d = TC.cached_cutout(s, cam, ccd, r0, c0, PC.SZ, f'pb{tic}')
    t = (d['TSTART'] + d['TSTOP'])/2; qq = d.get('DQUALITY', d.get('QUALITY')); fl = d['flux'].astype(float)
    ok = (qq == 0) & np.isfinite(fl).all(axis=(0, 1)); fl, t = fl[:, :, ok], t[ok]
    yy, xx = np.mgrid[:PC.SZ, :PC.SZ]; rr = np.hypot(yy - (row - r0), xx - (col - c0)); fl = fl - np.nanmedian(fl[rr >= 3.5], axis=0)
    out = []
    for R in RAD:
        ap = fl[rr <= R].sum(0); g = np.isfinite(ap) & (ap > 0)
        ev = PB.events(dict(TIME=t[g], SAP_FLUX=ap[g]/np.median(ap[g]), QUALITY=np.zeros(g.sum())), P, T0, T14, s)
        r = PB.fitsec(ev, T14, 0.25, f, PC.cad(s)); out.append(f'{r[0][1]*1e3:6.1f} +- {r[1][1]*1e3:.1f}')
    print(f'  sector {s:3d} (camera {cam} CCD {ccd}): ' + ' | '.join(out))
