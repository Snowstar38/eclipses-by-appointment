"""TIC 1340608: fixed-aperture light curves from the TESS full-frame cubes, every sector that holds the star.
Coverage (ffi_wcs.locate over sectors 1-111, and the bucket listing of QLP / TESS-SPOC / SPOC products): sectors 8, 35,
62, 89 (camera 2) and 99 (camera 1) only.
Per sector: a 15 x 15 pixel cutout at the WCS position; sky = per-frame median of the cutout's faintest third of pixels;
apertures 3 x 3 (main) and 5 x 5 (check) centred on the star's brightest pixel, plus the 3 x 3 flux of the bright star
about 7 px away (comparison) and the star's flux-weighted centroid; frames with no quality bit; cube mid-times moved
from the CCD reference pixel to the star (no BARYCORR added).
load(sector) -> dict(t, q, good, ap3, ap5, cmp3, bkg, cx, cy, med).  Cutouts and light curves are cached under
$TIC1340608_CACHE (default ~/.cache/eba-tess/tic1340608).
Run from the repository root (numpy; network on first use):
  python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic1340608/cube_lc.py
prints the per-sector aperture summary (cube-lc-output.txt) and writes windows.csv.gz (every frame within 0.45 d of a
predicted primary or secondary eclipse)."""
import os, sys, json, math, concurrent.futures as cf
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
for p in ('ffi-pixels', 'novelty'): sys.path.insert(0, os.path.join(ROOT, 'reviews', 'duet-findings', p))
CACHE = os.environ.get('TIC1340608_CACHE', os.path.expanduser('~/.cache/eba-tess/tic1340608'))
RA, DEC = 138.006900, -17.494889
P0, T0 = 7.830410, 4055.26900          # linear ephemeris of the sector 89 + 99 primaries (events.py); +-0.00003 d
PH2 = 0.4783                            # secondary phase predicted by Gaia's e cos w
# (camera, ccd, column, row) from ffi_wcs.locate(sector, RA, DEC); None elsewhere in sectors 1-111
LOC = {8: (2, 3, 2076.341, 372.900), 35: (2, 4, 1026.830, 404.890), 62: (2, 4, 1611.503, 143.497),
       89: (2, 4, 1751.902, 153.191), 99: (1, 1, 1772.860, 858.500)}
SIZE, H = 15, 7


def bary_delay(t, ra, dec):
    """Light time (d) observer -> barycentre for direction ra, dec (low-precision Sun; used only as a difference)."""
    n = np.asarray(t, float) + 2457000.0 - 2451545.0
    L = np.radians(280.460 + 0.9856474*n); g = np.radians(357.528 + 0.9856003*n)
    lam = L + np.radians(1.915)*np.sin(g) + np.radians(0.020)*np.sin(2*g)
    R = 1.00014 - 0.01671*np.cos(g) - 0.00014*np.cos(2*g); eps = math.radians(23.4393)
    a, d = math.radians(ra), math.radians(dec)
    x, y, z = math.cos(d)*math.cos(a), math.cos(d)*math.sin(a), math.sin(d)
    return -R*499.004784/86400.0*(x*np.cos(lam) + (y*math.cos(eps) + z*math.sin(eps))*np.sin(lam))


def cutout(s):
    os.makedirs(os.path.join(CACHE, 'cut'), exist_ok=True); p = os.path.join(CACHE, 'cut', f's{s}.npz')
    if os.path.exists(p): return np.load(p)
    import ffi_wcs as FW, tess_cube as TC
    cam, ccd, col, row = LOC[s]
    url = f'{TC.B}tess-s{s:04d}-{cam}-{ccd}-cube.fits'; L = TC.layout(url); T = TC.times(url, L)
    col0, row0 = int(round(col)) - H, int(round(row)) - H; n1, N, ncol, nrow = L['n']

    def r(j):
        a = L['data'] + 4*n1*N*((row0 + j)*ncol + col0)
        return np.frombuffer(TC.get(url, a, a + 4*n1*N*SIZE), '>f4').reshape(SIZE, N, n1)
    with cf.ThreadPoolExecutor(8) as ex: c = np.stack(list(ex.map(r, range(SIZE))))
    w = FW.cube_meta(s, cam, ccd)['wcs']
    np.savez_compressed(p, flux=c[..., 0].astype(np.float32), err=c[..., 1].astype(np.float32), col0=col0, row0=row0, col=col, row=row,
                        cam=cam, ccd=ccd, crval=[w['CRVAL1'], w['CRVAL2']], **T)
    return np.load(p)


def load(s, pixels=False):
    z = cutout(s); c = z['flux'].astype(float); N = c.shape[2]
    t = (z['TSTART'] + z['TSTOP'])/2; q = z['DQUALITY'] if 'DQUALITY' in z.files else np.zeros(N)
    t = t + (bary_delay(t, RA, DEC) - bary_delay(t, *z['crval']))
    fin = np.isfinite(c).all(axis=(0, 1)) & np.isfinite(t) & (c.reshape(-1, N).max(axis=0) > 0)
    ok = fin & (q == 0)
    med = np.nanmedian(c[:, :, ok], axis=2)
    ax, ay = float(z['col']) - int(z['col0']), float(z['row']) - int(z['row0'])
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    j = np.argmax(np.where((abs(xx - ax) <= 1.5) & (abs(yy - ay) <= 1.5), med, -1)); py, px = divmod(j, SIZE)
    far = ((abs(xx - px) >= 5) | (abs(yy - py) >= 5)) & (xx >= 1) & (xx <= 13) & (yy >= 1) & (yy <= 13)
    j = np.argmax(np.where(far, med, -1)); qy, qx = divmod(j, SIZE)
    bkg = np.median(c[med <= np.percentile(med, 33)], axis=0); cb = c - bkg[None, None, :]
    ap3 = cb[py - 1:py + 2, px - 1:px + 2].sum(axis=(0, 1)); ap5 = cb[py - 2:py + 3, px - 2:px + 3].sum(axis=(0, 1))
    cmp3 = cb[qy - 1:qy + 2, qx - 1:qx + 2].sum(axis=(0, 1))
    w = cb[py - 2:py + 3, px - 2:px + 3]
    with np.errstate(invalid='ignore', divide='ignore'):
        cx = (w*xx[py - 2:py + 3, px - 2:px + 3][:, :, None]).sum(axis=(0, 1))/ap5
        cy = (w*yy[py - 2:py + 3, px - 2:px + 3][:, :, None]).sum(axis=(0, 1))/ap5
    good = ok & np.isfinite(ap3) & (ap3 > 0)
    d = dict(t=t, q=q, good=good, ap3=ap3, ap5=ap5, cmp3=cmp3, bkg=bkg, cx=cx, cy=cy, med=med, px=px, py=py, qx=qx, qy=qy, wcs_xy=(ax, ay),
             cam=int(z['cam']), ccd=int(z['ccd']))
    if pixels: d['cube'] = cb
    return d


if __name__ == '__main__':
    import pandas as pd
    rows = []
    print('TIC 1340608 cube photometry: sector, camera-ccd, star pixel in the cutout (WCS position), good/all frames, span BTJD, cadence,')
    print('  median 3x3 and 5x5 flux (e/s), 3x3/5x5, comparison 3x3, sky; point scatter of the 3x3 curve')
    for s in sorted(LOC):
        d = load(s); g = d['good']; t = d['t']
        f = d['ap3'][g]/np.median(d['ap3'][g])
        print(f"  s{s:<3d} {d['cam']}-{d['ccd']}  pixel ({d['px']},{d['py']}) (wcs {d['wcs_xy'][0]:.2f},{d['wcs_xy'][1]:.2f})  {g.sum()}/{len(g)}  {t[g].min():.2f}-{t[g].max():.2f}  "
              f"{np.median(np.diff(t))*1440:.2f} min  ap3 {np.median(d['ap3'][g]):.0f}  ap5 {np.median(d['ap5'][g]):.0f}  ratio {np.median(d['ap3'][g])/np.median(d['ap5'][g]):.3f}  "
              f"comparison {np.median(d['cmp3'][g]):.0f}  sky {np.median(d['bkg'][g]):.0f}  scatter {np.std(np.diff(f))/np.sqrt(2)*1e3:.2f} ppt")
        for kind, ph in (('P', 0.0), ('S', PH2)):
            for n in range(int((t[g].min() - T0)/P0) - 2, int((t[g].max() - T0)/P0) + 2):
                tc = T0 + (n + ph)*P0; m = (np.abs(t - tc) < 0.45) & np.isfinite(d['ap3'])
                if m.sum() < 5: continue
                for i in np.where(m)[0]:
                    rows.append((s, kind, n, round(t[i], 6), int(d['q'][i]), round(d['ap3'][i], 2), round(d['ap5'][i], 2), round(d['cmp3'][i], 1), round(d['bkg'][i], 2)))
    pd.DataFrame(rows, columns='sector kind cycle btjd quality ap3 ap5 cmp3 sky'.split()).to_csv(os.path.join(HERE, 'windows.csv.gz'), index=False)
