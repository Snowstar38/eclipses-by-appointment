"""TIC 239208882: every TESS light curve of the star, cut to windows around its eclipses -> windows.csv.

Coverage (ffi_wcs.locate over all 16 cubes of sectors 1-111): on silicon only in sectors 46 (cam 3 ccd 1), 49 (cam 1 ccd 3)
and 72 (cam 4 ccd 1); 34 px outside the science columns in s22 and 29 rows off the top in s45; no cube from year 7-8
(s84-111) holds it. No SPOC 2-min target. Products per sector: QLP (SAP_FLUX, not the detrended flux), TESS-SPOC (SAP_FLUX)
and this script's own aperture photometry from the FFI cubes (15 x 15 cutout, background = median of the faintest third
of the pixels per frame, 3 x 3 pixel aperture; frame mid-times moved from the CCD reference pixel to the star, BARYCORR
not added). QLP clock corrections (duet-findings/timing/time_offsets.py) are zero in these three sectors.
All cadences are kept with their quality flag (flag column; cube = DQUALITY): the sector-72 primary lies wholly in
flagged (scattered-light) cadences and is absent from quality-0 data.
Windows: +-0.75 d around each primary and secondary (centres listed in WIN).
Run from the repository root (numpy, astropy; network for the first run; caches in ~/.cache/eba-tess):
  python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic239208882/extract.py"""
import os, sys, math, urllib.request, concurrent.futures as cf
import numpy as np
from astropy.io import fits
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..', '..')
for p in ('ffi-pixels', 'novelty', 'timing'): sys.path.insert(0, os.path.join(ROOT, 'reviews', 'duet-findings', p))
import ffi_wcs as FW, tess_cube as TC
from time_offsets import correction_min
TIC = 239208882; RA, DEC = 169.709562150055, 16.6154464788126
B = 'https://stpubdata.s3.amazonaws.com/'; CACHE = os.path.expanduser('~/.cache/eba-tess')
CUBES = {46: (3, 1, 324.270, 1465.606), 49: (1, 3, 854.199, 949.934), 72: (4, 1, 89.066, 1497.627)}
KEYS = {(s, 'qlp'): f'mast/hlsp/qlp/s{s:04d}/0000/0002/3920/8882/hlsp_qlp_tess_ffi_s{s:04d}-0000000239208882_tess_v01_llc.fits' for s in CUBES}
KEYS.update({(s, 'tess-spoc'): f'mast/hlsp/tess-spoc/s{s:04d}/target/0000/0002/3920/8882/hlsp_tess-spoc_tess_phot_0000000239208882-s{s:04d}_tess_v1_lc.fits' for s in CUBES})
# (kind, cycle, approximate centre BTJD); cycle counts primaries from the first one in sector 46
WIN = [('P', 0, 2555.795), ('S', 0, 2561.669), ('P', 1, 2572.905), ('S', 1, 2578.78), ('P', 5, 2641.271), ('S', 5, 2647.249),
       ('P', 6, 2658.365), ('S', 6, 2664.35), ('S', 41, 3262.987), ('P', 42, 3274.14), ('S', 42, 3280.09)]
SIZE = 15; H = 7


def bary_delay(t, ra, dec):
    n = np.asarray(t, float) + 2457000.0 - 2451545.0
    L = np.radians(280.460 + 0.9856474*n); g = np.radians(357.528 + 0.9856003*n)
    lam = L + np.radians(1.915)*np.sin(g) + np.radians(0.020)*np.sin(2*g); R = 1.00014 - 0.01671*np.cos(g) - 0.00014*np.cos(2*g)
    eps = math.radians(23.4393); a, d = math.radians(ra), math.radians(dec)
    x, y, z = math.cos(d)*math.cos(a), math.cos(d)*math.sin(a), math.sin(d)
    return -R*499.004784/86400.0*(x*np.cos(lam) + (y*math.cos(eps) + z*math.sin(eps))*np.sin(lam))


def cube(s):
    """(t at star, flux cube [row, col, frame], DQUALITY, col0, row0) for the 15 x 15 cutout; cached"""
    os.makedirs(CACHE, exist_ok=True); f = os.path.join(CACHE, f'tic{TIC}-cube-s{s:04d}.npz')
    if not os.path.exists(f):
        cam, ccd, col, row = CUBES[s]; url = f'{TC.B}tess-s{s:04d}-{cam}-{ccd}-cube.fits'
        L = TC.layout(url); T = TC.times(url, L); col0, row0 = int(round(col)) - H, int(round(row)) - H; n1, N, ncol, nrow = L['n']

        def one(j):
            a = L['data'] + 4*n1*N*((row0 + j)*ncol + col0)
            return np.frombuffer(TC.get(url, a, a + 4*n1*N*SIZE), '>f4').reshape(SIZE, N, n1)[..., 0]
        with cf.ThreadPoolExecutor(8) as ex: fl = np.stack(list(ex.map(one, range(SIZE)))).astype(np.float32)
        t = (T['TSTART'] + T['TSTOP'])/2; w = FW.cube_meta(s, cam, ccd)['wcs']
        t = t + (bary_delay(t, RA, DEC) - bary_delay(t, w['CRVAL1'], w['CRVAL2']))
        np.savez_compressed(f, flux=fl, t=t, q=T.get('DQUALITY', np.zeros(len(t))), col0=col0, row0=row0)
    z = np.load(f); return z['t'], z['flux'], z['q'], int(z['col0']), int(z['row0'])


def cube_lc(s, half=1):
    t, fl, q, col0, row0 = cube(s); cam, ccd, col, row = CUBES[s]
    ok = np.isfinite(fl).all(axis=(0, 1)) & np.isfinite(t)
    med = np.nanmedian(fl[:, :, ok], axis=2); faint = med <= np.percentile(med, 33)
    bkg = np.median(fl[faint], axis=0); cb = fl - bkg[None, None, :]
    ax, ay = int(round(col - col0)), int(round(row - row0))
    ap = cb[ay - half:ay + half + 1, ax - half:ax + half + 1].sum(axis=(0, 1)).astype(float)
    m = ok & np.isfinite(ap) & (ap > 0)
    return t[m], ap[m], q[m].astype(int), bkg[m]


def hlsp(s, prod):
    k = KEYS[(s, prod)]; f = os.path.join(CACHE, k.split('/')[-1]); os.makedirs(CACHE, exist_ok=True)
    if not os.path.exists(f): urllib.request.urlretrieve(B + k, f + '.part'); os.rename(f + '.part', f)
    d = fits.open(f)[1].data; t = np.array(d['TIME'], float); fl = np.array(d['SAP_FLUX'], float); q = np.array(d['QUALITY']).astype(int)
    m = np.isfinite(t) & np.isfinite(fl) & (fl > 0); t, fl, q = t[m], fl[m], q[m]
    if prod == 'qlp': t = t - correction_min(np.full(len(t), s), t, RA, DEC, tic=TIC)/1440
    return t, fl, q, np.array(d['SAP_BKG'], float)[m]


def main():
    rows = []
    for s in CUBES:
        for prod in ('qlp', 'tess-spoc', 'cube'):
            t, f, q, bk = cube_lc(s) if prod == 'cube' else hlsp(s, prod)
            ref = np.median(f[q == 0]) if (q == 0).sum() > 50 else np.median(f)
            for kind, n, tc in WIN:
                w = np.abs(t - tc) < 0.75
                if w.sum() < 5: continue
                for a, b, c, d in zip(t[w], f[w]/ref, q[w], bk[w]):
                    rows.append(f'{s},{prod},{kind},{n},{a:.6f},{b:.6f},{c},{d:.3f}')
            print(s, prod, len(t), 'cadence s', round(float(np.median(np.diff(t)))*86400, 1), flush=True)
    open(os.path.join(HERE, 'windows.csv'), 'w').write('sector,product,kind,cycle,btjd,flux,flag,bkg\n' + '\n'.join(rows) + '\n')
    print(len(rows), 'rows')


if __name__ == '__main__':
    main()
