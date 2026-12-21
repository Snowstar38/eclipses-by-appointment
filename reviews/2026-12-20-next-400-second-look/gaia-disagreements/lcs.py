"""Light curves for the Gaia-disagreement stars: every TESS sector 1-111 that holds each star (ffi_wcs.locate on every
cube and the bucket listing of SPOC / TESS-SPOC / QLP products; coverage in LOC below).
1. Own photometry from the full-frame cubes: 15 x 15 cutout at the WCS position, sky = per-frame median of the faintest
   third of the cutout, fixed 3 x 3 and 5 x 5 apertures on the star's brightest pixel, flux-weighted centroid; cube
   mid-times (TSTART+TSTOP)/2 moved from the CCD reference pixel to the star (no BARYCORR added).
2. QLP SAP flux (clock-corrected with duet-findings/timing/time_offsets.py where used) and TESS-SPOC SAP/PDCSAP.
Cutouts and products are cached under ~/.cache/eba-tess/gaia-disagree. load_cube(tic, s), load_prod(tic, s, kind).
Run from the repository root: python3 reviews/2026-12-20-next-400-second-look/gaia-disagreements/lcs.py  (prints coverage)"""
import os, sys, math, urllib.request, concurrent.futures as cf
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
REV = os.environ.get('EBA_REVIEWS', os.path.abspath(os.path.join(HERE, '..', '..')))
for p in ('duet-findings/timing', 'duet-findings/ffi-pixels', 'duet-findings/novelty', '2026-12-19-dr4-fold-review/scripts'):
    sys.path.insert(0, os.path.join(REV, p))
CACHE = os.path.expanduser('~/.cache/eba-tess/gaia-disagree')
B = 'https://stpubdata.s3.amazonaws.com/'
STARS = {285396965: (273.092765925368, 20.9815899715462), 444131502: (299.993137813123, -28.4317535750552),
         13495201: (300.75906766402, -12.6842065217189), 258340407: (270.963697642643, 34.4806381673524)}
# sector: (camera, ccd, column, row) from ffi_wcs.locate; no other sector 1-111 holds the star
LOC = {285396965: {26: (1, 4, 381.100, 1319.045), 40: (1, 3, 555.067, 1435.212), 80: (2, 2, 575.747, 1919.089)},
       444131502: {27: (1, 3, 1990.355, 316.732), 67: (1, 3, 1464.011, 54.619), 92: (2, 4, 1429.729, 1869.981), 94: (1, 3, 1131.284, 60.960)},
       13495201: {54: (1, 4, 93.077, 296.717), 81: (1, 3, 1308.039, 36.889), 92: (2, 2, 1165.660, 1668.251)},
       258340407: {40: (1, 2, 1418.049, 382.128), 52: (1, 1, 133.725, 214.379), 53: (1, 2, 257.518, 555.964), 79: (1, 1, 486.406, 66.268),
                   80: (3, 1, 1513.943, 488.494)}}
# products on the bucket (sector: kinds)
PROD = {285396965: {26: ('tess-spoc', 'qlp'), 40: ('tess-spoc', 'qlp'), 80: ('tess-spoc', 'qlp')},
        444131502: {27: ('qlp',), 67: ('qlp',), 92: ('qlp',), 94: ('qlp',)},
        13495201: {54: ('tess-spoc', 'qlp'), 81: ('qlp',), 92: ('qlp',)},
        258340407: {26: ('qlp',), 40: ('qlp',), 52: ('tess-spoc', 'qlp'), 53: ('tess-spoc', 'qlp'), 79: ('qlp',), 80: ('qlp',)}}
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


def cutout(tic, s):
    os.makedirs(CACHE, exist_ok=True); p = os.path.join(CACHE, f'cut-{tic}-s{s}.npz')
    if os.path.exists(p): return np.load(p)
    import ffi_wcs as FW, tess_cube as TC
    cam, ccd, col, row = LOC[tic][s]
    url = f'{TC.B}tess-s{s:04d}-{cam}-{ccd}-cube.fits'; L = TC.layout(url); T = TC.times(url, L)
    col0, row0 = int(round(col)) - H, int(round(row)) - H; n1, N, ncol, nrow = L['n']
    row0 = min(max(row0, 0), nrow - SIZE); col0 = min(max(col0, 0), ncol - SIZE)

    def r(j):
        a = L['data'] + 4*n1*N*((row0 + j)*ncol + col0)
        return np.frombuffer(TC.get(url, a, a + 4*n1*N*SIZE), '>f4').reshape(SIZE, N, n1)
    with cf.ThreadPoolExecutor(8) as ex: c = np.stack(list(ex.map(r, range(SIZE))))
    w = FW.cube_meta(s, cam, ccd)['wcs']
    np.savez_compressed(p, flux=c[..., 0].astype(np.float32), col0=col0, row0=row0, col=col, row=row,
                        cam=cam, ccd=ccd, crval=[w['CRVAL1'], w['CRVAL2']], **T)
    return np.load(p)


def load_cube(tic, s, pixels=False):
    ra, dec = STARS[tic]
    z = cutout(tic, s); c = z['flux'].astype(float); N = c.shape[2]
    t = (z['TSTART'] + z['TSTOP'])/2; q = z['DQUALITY'] if 'DQUALITY' in z.files else np.zeros(N)
    t = t + (bary_delay(t, ra, dec) - bary_delay(t, *z['crval']))
    fin = np.isfinite(c).all(axis=(0, 1)) & np.isfinite(t) & (c.reshape(-1, N).max(axis=0) > 0)
    ok = fin & (q == 0)
    med = np.nanmedian(c[:, :, ok], axis=2)
    ax, ay = float(z['col']) - int(z['col0']), float(z['row']) - int(z['row0'])
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    j = np.argmax(np.where((abs(xx - ax) <= 1.5) & (abs(yy - ay) <= 1.5), med, -1)); py, px = divmod(j, SIZE)
    py = min(max(py, 2), SIZE - 3); px = min(max(px, 2), SIZE - 3)
    bkg = np.median(c[med <= np.percentile(med, 33)], axis=0); cb = c - bkg[None, None, :]
    ap3 = cb[py - 1:py + 2, px - 1:px + 2].sum(axis=(0, 1)); ap5 = cb[py - 2:py + 3, px - 2:px + 3].sum(axis=(0, 1))
    w = cb[py - 2:py + 3, px - 2:px + 3]
    with np.errstate(invalid='ignore', divide='ignore'):
        cx = (w*xx[py - 2:py + 3, px - 2:px + 3][:, :, None]).sum(axis=(0, 1))/ap5
        cy = (w*yy[py - 2:py + 3, px - 2:px + 3][:, :, None]).sum(axis=(0, 1))/ap5
    good = fin & np.isfinite(ap3) & (ap3 > 0)
    d = dict(t=t, q=q, fin=good, good=good & (q == 0), ap3=ap3, ap5=ap5, bkg=bkg, cx=cx, cy=cy, med=med, px=px, py=py, wcs_xy=(ax, ay))
    if pixels: d['cube'] = cb
    return d


def load_prod(tic, s, kind):
    """kind 'qlp' or 'tess-spoc'. Returns dict(t, sap, q[, pdc, bkg]); QLP times are raw (use time_offsets for the clock)."""
    from astropy.io import fits
    t16 = f'{int(tic):016d}'; tp = f'{t16[0:4]}/{t16[4:8]}/{t16[8:12]}/{t16[12:16]}/'
    if kind == 'qlp':
        v = 'v02' if 74 <= s <= 79 else 'v01'
        cands = [f'mast/hlsp/qlp/s{s:04d}/{tp}hlsp_qlp_tess_ffi_s{s:04d}-{t16}_tess_{vv}_llc.fits' for vv in (v, 'v01', 'v02')]
    else:
        cands = [f'mast/hlsp/tess-spoc/s{s:04d}/target/{tp}hlsp_tess-spoc_tess_phot_{t16}-s{s:04d}_tess_v1_lc.fits']
    os.makedirs(CACHE, exist_ok=True)
    for k in cands:
        p = os.path.join(CACHE, k.split('/')[-1])
        if not os.path.exists(p):
            try: urllib.request.urlretrieve(B + k, p + '.part'); os.rename(p + '.part', p)
            except Exception: continue
        d = fits.open(p)[1].data; n = d.columns.names
        out = dict(t=np.array(d['TIME'], float), sap=np.array(d['SAP_FLUX'], float), q=np.array(d['QUALITY'], float))
        if 'PDCSAP_FLUX' in n: out['pdc'] = np.array(d['PDCSAP_FLUX'], float)
        if 'KSPSAP_FLUX' in n: out['ksp'] = np.array(d['KSPSAP_FLUX'], float)
        if 'SAP_BKG' in n: out['bkg'] = np.array(d['SAP_BKG'], float)
        return out
    return None


if __name__ == '__main__':
    only = [int(a) for a in sys.argv[1:]] or list(LOC)
    for tic in only:
        for s in LOC[tic]:
            d = load_cube(tic, s); g = d['good']; f = d['ap3'][g]/np.median(d['ap3'][g])
            print(f"TIC {tic} s{s}: cube frames {g.sum()}/{len(g)} BTJD {d['t'][d['fin']].min():.2f}-{d['t'][d['fin']].max():.2f} cadence {np.median(np.diff(d['t']))*1440:.1f} min, "
                  f"pixel ({d['px']},{d['py']}) wcs ({d['wcs_xy'][0]:.2f},{d['wcs_xy'][1]:.2f}), ap3 {np.median(d['ap3'][g]):.0f} e/s, ap3/ap5 {np.median(d['ap3'][g])/np.median(d['ap5'][g]):.3f}, "
                  f"scatter {np.std(np.diff(f))/np.sqrt(2)*1e3:.2f} ppt; products {PROD[tic].get(s, ())}", flush=True)
            for k in PROD[tic].get(s, ()): load_prod(tic, s, k)
        for s in PROD[tic]:
            for k in PROD[tic][s]: load_prod(tic, s, k)
