"""R1732 (TIC 47056924): where on the sky is sector 8's extra dip at BTJD 1528.21 (29% deep in QLP, two days after a
primary eclipse, no eclipse of the pair due)?  The sector-8 full-frame cube (11 x 11 cutout about the star from ffi_wcs.locate,
background from the faintest third of the pixels, frames with no quality bit; cube_retime.cube_lc's reduction) is read, and
for each dip, the extra one and the pair's primary at 1526.23, a difference image is formed: the mean of frames outside
(|t - tc| 0.35-0.9 d) minus the mean of frames in the core (|t - tc| < 0.06 d). Printed: each image's flux-weighted centroid
offset from the star's own pixel (from the cube WCS and the catalogue position), the 3 x 3 aperture depth of each dip,
and the correlation of the two images; the out-of-dip image's centroid is the reference for the star's light.
Run from the repository root (network): python3 reviews/duet-findings/triples/r1732_tertiary_pixels.py > reviews/duet-findings/triples/r1732-tertiary-pixels-output.txt"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..')
for p in (os.path.join(HERE, '..', 'timing'), os.path.join(HERE, '..', 'ffi-pixels'), os.path.join(HERE, '..', 'novelty'),
          os.path.join(ROOT, 'reviews', '2026-12-19-dr4-fold-review', 'scripts')):
    sys.path.insert(0, p)
import ffi_wcs as FW, pix as X, eclib as E, tess_cube as TC  # noqa: E402
S = 8; DIPS = (('primary eclipse', 1526.225), ('extra dip', 1528.21))


def main():
    h = pd.read_csv(os.path.join(ROOT, 'catalogue', 'systems-table.csv')); h = h[h.row_id == 'R1732'].iloc[0]
    ra, dec = h.ra_deg, h.dec_deg
    cam, ccd, col, row = FW.locate(S, ra, dec)[0]
    L = X.layout(S, cam, ccd); col0, row0 = int(round(col)) - X.H, int(round(row)) - X.H
    cube = X.cutout(L, row0, col0).astype(float)
    LL = TC.layout(L['url']); T = TC.times(L['url'], LL)
    t = (T['TSTART'] + T['TSTOP'])/2; q = T.get('DQUALITY', np.zeros(len(t)))
    w = FW.cube_meta(S, cam, ccd)['wcs']; t = t + (E.bary_delay(t, ra, dec) - E.bary_delay(t, w['CRVAL1'], w['CRVAL2']))
    ok = (q == 0) & np.isfinite(cube).all(axis=(0, 1)) & np.isfinite(t)
    med = np.nanmedian(cube[:, :, ok], axis=2); faint = med <= np.percentile(med, 33)
    bkg = np.median(cube[faint], axis=0); cb = cube - bkg[None, None, :]
    sx, sy = col - col0, row - row0; ax, ay = int(round(sx)), int(round(sy))
    yy, xx = np.mgrid[0:cb.shape[0], 0:cb.shape[1]]
    print(f"R1732 sector {S}: camera {cam} CCD {ccd}, star at cutout pixel ({sx:.2f}, {sy:.2f}); {ok.sum()} good frames")
    ref = np.nanmedian(cb[:, :, ok], axis=2)
    cx, cy = (ref*xx).sum()/ref.sum(), (ref*yy).sum()/ref.sum()
    print(f"  median image centroid ({cx:.2f}, {cy:.2f}); 3x3 aperture flux share of the cutout {ref[ay-1:ay+2, ax-1:ax+2].sum()/ref.sum():.2f}")
    imgs = {}
    for name, tc in DIPS:
        cin = ok & (np.abs(t - tc) < 0.06); cout = ok & (np.abs(t - tc) > 0.35) & (np.abs(t - tc) < 0.9)
        D = np.nanmean(cb[:, :, cout], axis=2) - np.nanmean(cb[:, :, cin], axis=2); imgs[name] = D
        ap = lambda img: img[ay-1:ay+2, ax-1:ax+2].sum()
        dep = ap(D)/ap(np.nanmean(cb[:, :, cout], axis=2))
        Dp = np.clip(D, 0, None); dx, dy = (Dp*xx).sum()/Dp.sum(), (Dp*yy).sum()/Dp.sum()
        pk = np.unravel_index(np.argmax(D), D.shape)
        noise = np.std(np.diff(cb[ay, ax, cout]))/np.sqrt(2)/np.sqrt(cin.sum())
        print(f"  {name} at BTJD {tc}: {cin.sum()} core frames, {cout.sum()} outside; 3x3 depth {dep:.3f}; difference-image "
              f"centroid ({dx:.2f}, {dy:.2f}) = offset ({dx - sx:+.2f}, {dy - sy:+.2f}) px from the star; brightest difference pixel "
              f"(x {pk[1]}, y {pk[0]}); peak / single-pixel noise {D.max()/noise:.0f}")
        print('    difference image (central 5 x 5, % of the star pixel\'s median):')
        for r_ in range(ay - 2, ay + 3):
            print('     ' + ' '.join(f"{100*D[r_, c_]/ref[ay, ax]:6.1f}" for c_ in range(ax - 2, ax + 3)))
    a, b = imgs['primary eclipse'].ravel(), imgs['extra dip'].ravel()
    print(f"  correlation of the two difference images over the cutout: {np.corrcoef(a, b)[0, 1]:.3f}; "
          f"amplitude ratio (least squares) {np.dot(a, b)/np.dot(a, a):.3f}")
    # the light curve of the 3x3 aperture around the dip
    ap_ = cb[ay-1:ay+2, ax-1:ax+2].sum(axis=(0, 1)); n = ap_/np.median(ap_[ok])
    m = ok & (t > 1527.8) & (t < 1528.6)
    print('  3x3 aperture flux, BTJD 1527.8-1528.6:')
    for tt, ff in zip(t[m], n[m]): print(f"    {tt:.4f} {ff:.4f}")


if __name__ == '__main__':
    main()
