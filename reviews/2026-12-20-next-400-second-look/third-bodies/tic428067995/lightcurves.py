"""TIC 428067995: light curves for sectors 18, 58, 85 (the only sectors 1-111 that hold the star: ffi_wcs.locate on every
cube of sectors 14-26, 40-60, 70-111 and the bucket listing of SPOC / TESS-SPOC / QLP products for sectors 1-110).
1. Own photometry from the full-frame cubes (camera 2, CCD 4 in all three): 15 x 15 cutout, background = median of the
   faintest third of the pixels per frame, fixed 3 x 3 and 5 x 5 apertures on the star's pixel; frame mid-times
   (TSTART+TSTOP)/2 moved from the CCD reference pixel to the star (no BARYCORR added). All frames kept with their
   DQUALITY; selection happens downstream.
2. QLP SAP flux (raw TIME; the clock is checked against the cube in events.py) and TESS-SPOC SAP/PDCSAP (sector 58).
Cutouts and products are cached in ~/.cache/eba-tess/tic428067995 (about 35 MB); writes lc.npz there.
Run from the repository root: python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic428067995/lightcurves.py"""
import os, sys, math, urllib.request
import numpy as np
from astropy.io import fits
HERE = os.path.dirname(os.path.abspath(__file__)); REV = os.path.join(HERE, '..', '..', '..')
for p in ('duet-findings/timing', 'duet-findings/ffi-pixels', 'duet-findings/novelty'): sys.path.insert(0, os.path.join(REV, p))
TIC = 428067995; RA, DEC = 42.3717319969481, 49.7377214369069
CACHE = os.path.expanduser('~/.cache/eba-tess/tic428067995')
LOC = {18: (2, 4, 535.106, 349.540), 58: (2, 4, 982.856, 77.142), 85: (2, 4, 1486.663, 101.128)}   # ffi_wcs.locate
B = 'https://stpubdata.s3.amazonaws.com/'
PROD = ['mast/hlsp/qlp/s0018/0000/0004/2806/7995/hlsp_qlp_tess_ffi_s0018-0000000428067995_tess_v01_llc.fits',
        'mast/hlsp/qlp/s0058/0000/0004/2806/7995/hlsp_qlp_tess_ffi_s0058-0000000428067995_tess_v01_llc.fits',
        'mast/hlsp/qlp/s0085/0000/0004/2806/7995/hlsp_qlp_tess_ffi_s0085-0000000428067995_tess_v01_llc.fits',
        'mast/hlsp/tess-spoc/s0058/target/0000/0004/2806/7995/hlsp_tess-spoc_tess_phot_0000000428067995-s0058_tess_v1_lc.fits']
SIZE = 15; H = 7


def bary_delay(t_btjd, ra, dec):
    """as eclib.bary_delay of the fold review: low-precision Sun, good to ~1 s for a difference of two directions"""
    n = np.asarray(t_btjd, float) + 2457000.0 - 2451545.0
    L = np.radians(280.460 + 0.9856474*n); g = np.radians(357.528 + 0.9856003*n)
    lam = L + np.radians(1.915)*np.sin(g) + np.radians(0.020)*np.sin(2*g)
    R = 1.00014 - 0.01671*np.cos(g) - 0.00014*np.cos(2*g); eps = math.radians(23.4393)
    a, d = math.radians(ra), math.radians(dec)
    x, y, z = math.cos(d)*math.cos(a), math.cos(d)*math.sin(a), math.sin(d)
    ye = y*math.cos(eps) + z*math.sin(eps)
    return -R*499.004784/86400.0*(x*np.cos(lam) + ye*np.sin(lam))


def cube(s):
    import ffi_wcs as FW, tess_cube as TC
    os.makedirs(CACHE, exist_ok=True); out = os.path.join(CACHE, f'cube-s{s}.npz')
    if not os.path.exists(out):
        cam, ccd, col, row = LOC[s]; url = f'{TC.B}tess-s{s:04d}-{cam}-{ccd}-cube.fits'
        L = TC.layout(url); T = TC.times(url, L); col0, row0 = int(round(col)) - H, int(round(row)) - H
        f, e = TC.cutout(url, L, row0, col0, SIZE); w = FW.cube_meta(s, cam, ccd)['wcs']
        np.savez_compressed(out, flux=f, err=e, col0=col0, row0=row0, col=col, row=row, crval=[w['CRVAL1'], w['CRVAL2']], **T)
    return np.load(out)


def cube_lc(s):
    z = cube(s); f = z['flux'].astype(float); t = (z['TSTART'] + z['TSTOP'])/2; q = z['DQUALITY']
    t = t + bary_delay(t, RA, DEC) - bary_delay(t, *z['crval'])
    good = (q == 0) & np.isfinite(f).all(axis=(0, 1))
    med = np.nanmedian(f[:, :, good], axis=2); faint = med <= np.percentile(med, 33)
    bkg = np.nanmedian(f[faint], axis=0); fb = f - bkg[None, None, :]
    c = H                                                          # star's pixel is the cutout centre
    a3 = fb[c-1:c+2, c-1:c+2].sum(axis=(0, 1)); a5 = fb[c-2:c+3, c-2:c+3].sum(axis=(0, 1))
    w = np.clip(fb[c-2:c+3, c-2:c+3], 0, None); yy, xx = np.mgrid[-2:3, -2:3]
    cx = (w*xx[:, :, None]).sum(axis=(0, 1))/w.sum(axis=(0, 1)); cy = (w*yy[:, :, None]).sum(axis=(0, 1))/w.sum(axis=(0, 1))
    return dict(t=t, a3=a3, a5=a5, bkg=bkg, q=q, cx=cx, cy=cy, traw=(z['TSTART'] + z['TSTOP'])/2)


def product(k):
    os.makedirs(CACHE, exist_ok=True); p = os.path.join(CACHE, k.split('/')[-1])
    if not os.path.exists(p): urllib.request.urlretrieve(B + k, p)
    return fits.open(p)[1].data


def main():
    out = {}
    for s in LOC:
        for k, v in cube_lc(s).items(): out[f'cube{s}_{k}'] = v
    for k in PROD:
        d = product(k); s = int(k.split('/s00')[1][:2]); tag = 'qlp' if 'qlp' in k else 'tspoc'
        out[f'{tag}{s}_t'] = np.array(d['TIME'], float); out[f'{tag}{s}_sap'] = np.array(d['SAP_FLUX'], float)
        out[f'{tag}{s}_q'] = np.array(d['QUALITY'], float)
        if tag == 'tspoc': out[f'{tag}{s}_pdc'] = np.array(d['PDCSAP_FLUX'], float)
        if tag == 'qlp' and 'SAP_BKG' in d.columns.names: out[f'{tag}{s}_bkg'] = np.array(d['SAP_BKG'], float)
    np.savez_compressed(os.path.join(CACHE, 'lc.npz'), **out)
    for k, v in out.items():
        if k.endswith('_t'): print(k, len(v), np.nanmin(v), np.nanmax(v))


if __name__ == '__main__':
    main()
