"""TIC 239208882: is the dip on the target? In/out-of-eclipse difference images from the FFI-cube cutouts (extract.cube)
at one primary per sector (46, 49 and the flagged-cadence primary of 72). Prints the flux-weighted centroid of the missing
light and of the star's own image inside the central 5 x 5 pixels, and the eclipse depth in 1 x 1, 3 x 3 and 5 x 5 pixel
apertures (a diluted or off-target signal changes depth with aperture). Run from the repository root:
  python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic239208882/pixel_check.py > .../pixel-check-output.txt"""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract as X
for s, tc in ((46, 2572.9054), (49, 2658.3630), (72, 3274.1669)):
    t, fl, q, col0, row0 = X.cube(s); cam, ccd, col, row = X.CUBES[s]
    ok = np.isfinite(fl).all(axis=(0, 1))
    inn = ok & (np.abs(t - tc) < 0.04); out = ok & (np.abs(t - tc) > 0.13) & (np.abs(t - tc) < 0.40)
    med = np.nanmedian(fl[:, :, out], axis=2); faint = med <= np.percentile(med, 33)
    cb = fl - np.median(fl[faint], axis=0)[None, None, :]
    I0 = cb[:, :, out].mean(axis=2); I1 = cb[:, :, inn].mean(axis=2); D = I0 - I1
    ax, ay = int(round(col - col0)), int(round(row - row0)); sl = (slice(ay - 2, ay + 3), slice(ax - 2, ax + 3))
    yy, xx = np.mgrid[ay - 2:ay + 3, ax - 2:ax + 3]
    cen = lambda im: (float((im[sl]*xx).sum()/im[sl].sum()) + col0, float((im[sl]*yy).sum()/im[sl].sum()) + row0)
    cd, cs = cen(np.clip(D, 0, None)), cen(np.clip(I0, 0, None))
    dep = [1e3*D[ay - h:ay + h + 1, ax - h:ax + h + 1].sum()/I0[ay - h:ay + h + 1, ax - h:ax + h + 1].sum() for h in (0, 1, 2)]
    peak = np.unravel_index(np.argmax(D), D.shape)
    print(f's{s} cam {cam} ccd {ccd}: {inn.sum()} in / {out.sum()} out frames; WCS position ({col:.2f}, {row:.2f}); star centroid ({cs[0]:.2f}, {cs[1]:.2f}); '
          f'missing-light centroid ({cd[0]:.2f}, {cd[1]:.2f}), offset {np.hypot(cd[0]-cs[0], cd[1]-cs[1]):.3f} px = {21*np.hypot(cd[0]-cs[0], cd[1]-cs[1]):.1f} arcsec; '
          f'difference peak at pixel ({peak[1]+col0}, {peak[0]+row0}); depth 1x1 {dep[0]:.1f}, 3x3 {dep[1]:.1f}, 5x5 {dep[2]:.1f} ppt')
