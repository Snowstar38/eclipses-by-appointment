"""Light curves for the eight tidally-excited-oscillation candidates, every TESS sector 1-111.

coverage(tic)  : sectors whose FFI cubes hold the star (duet-findings/ffi-pixels/ffi_wcs.locate over sectors 1-111) and
                 every QLP / TESS-SPOC / SPOC 2-min light curve on MAST's public bucket for those sectors.
curves(tic)    : dict (sector, product) -> (t, f, meta); t in BTJD with the QLP clock corrected
                 (duet-findings/timing/time_offsets.correction_min), f = flux / median - 1 in the product's simple-aperture
                 flux (QLP SAP_FLUX, TESS-SPOC / SPOC SAP_FLUX; PDCSAP kept in meta['pdc'] for SPOC products), quality 0 only.
                 Sectors with no light curve product are measured from the cube: 3 x 3 pixel aperture on the star's brightest
                 pixel, sky = per-frame median of the faintest third of an 11 x 11 cutout, cube mid-times moved from the
                 CCD reference pixel to the star (no BARYCORR added), product name 'cube'.
best(tic)      : one product per sector (SPOC 2-min binned to 10 min > TESS-SPOC > QLP > cube).
Caches under ~/.cache/eba-tess (FITS) and $TEO_CACHE (default ~/.cache/eba-tess/teo). Run from the repository root:
  python3 reviews/2026-12-20-next-400-second-look/tidal-oscillations/teo_data.py   -> coverage.csv, coverage-output.txt
"""
import os, re, sys, json, math, urllib.request, concurrent.futures as cf
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
for p in ('ffi-pixels', 'novelty', 'timing'): sys.path.insert(0, os.path.join(ROOT, 'reviews', 'duet-findings', p))
B = 'https://stpubdata.s3.amazonaws.com/'
FCACHE = os.path.expanduser('~/.cache/eba-tess')
CACHE = os.environ.get('TEO_CACHE', os.path.expanduser('~/.cache/eba-tess/teo'))
# TIC: (ra, dec, Gaia DR4 period, period error, e, e error, omega deg, omega error, T_p (d from DR4 reference epoch), T_p error)
STARS = {
    267288588: (175.969081609051, -55.7964497596255, 6.772404141962921, 0.00047410521, 0.5407, 0.0350, 216.26, 5.31, -0.77184, 0.0597),
    302048865: (357.625966262163, 17.6112543442468, 7.026976005361455, 0.00013149269, 0.5406, 0.0086, 98.05, 1.35, 2.21692, 0.0177),
    455246424: (126.110529507328, 0.94466405517382, 5.45496836633237, 0.00037671236, 0.4896, 0.0288, 147.21, 4.34, -1.54681, 0.0411),
    35652883: (148.830262401771, -44.0416711221619, 4.234053152131389, 0.00061837310, 0.3364, 0.1391, 75.07, 22.5, 1.24386, 0.2103),
    348833346: (134.609093820047, -14.2262067534325, 3.1471821144148, 0.00011817523, 0.2278, 0.0347, 316.08, 9.25, 0.98182, 0.0686),
    419196489: (286.982587067163, -6.43495942036052, 1.932988190240028, 0.00016287269, 0.3069, 0.1113, 38.54, 21.3, -0.22451, 0.1040),
    289113974: (114.990885896273, -17.3310818899499, 6.650826461161096, 0.00121316197, 0.5281, 0.1191, 281.86, 12.5, 1.51526, 0.1570),
    85290851: (52.5542092155238, 68.4334755439918, 1.6894687094477476, 0.00005021104, 0.2547, 0.0591, 30.26, 13.2, -0.81177, 0.0601),
}
NCLAIM = {267288588: 19, 302048865: 13, 455246424: 12, 35652883: 11, 348833346: 9, 419196489: 9, 289113974: 8, 85290851: 3}
# DR4 reference epoch J2017.5 = JD(TCB) 2457936.875 -> BTJD 936.875 (the 69 s TCB-TDB offset is ignored: far below T_p's error)
TREF = 2457936.875 - 2457000.0


def bary_delay(t, ra, dec):
    n = np.asarray(t, float) + 2457000.0 - 2451545.0
    L = np.radians(280.460 + 0.9856474*n); g = np.radians(357.528 + 0.9856003*n)
    lam = L + np.radians(1.915)*np.sin(g) + np.radians(0.020)*np.sin(2*g)
    R = 1.00014 - 0.01671*np.cos(g) - 0.00014*np.cos(2*g); eps = math.radians(23.4393)
    a, d = math.radians(ra), math.radians(dec)
    x, y, z = math.cos(d)*math.cos(a), math.cos(d)*math.sin(a), math.sin(d)
    return -R*499.004784/86400.0*(x*np.cos(lam) + (y*math.cos(eps) + z*math.sin(eps))*np.sin(lam))


def _ls(p):
    for _ in range(3):
        try:
            x = urllib.request.urlopen(B + '?list-type=2&prefix=' + p, timeout=40).read().decode()
            return [k for k in re.findall(r'<Key>([^<]+)</Key>', x) if k.endswith('lc.fits') or k.endswith('llc.fits')]
        except Exception:
            pass
    return []


def coverage(tic):
    os.makedirs(CACHE, exist_ok=True); p = os.path.join(CACHE, f'cov-{tic}.json')
    if os.path.exists(p): return json.load(open(p))
    import ffi_wcs as FW
    ra, dec = STARS[tic][:2]; loc = {}
    for s in range(1, 112):
        try: r = FW.locate(s, ra, dec)
        except Exception: r = []
        if r: loc[s] = [float(x) for x in r[0]]
    t = f'{int(tic):016d}'; tp = f'{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/'
    pre = [q for s in loc for q in (f'tess/public/tid/s{s:04d}/{tp}', f'mast/hlsp/tess-spoc/s{s:04d}/target/{tp}', f'mast/hlsp/qlp/s{s:04d}/{tp}')]
    with cf.ThreadPoolExecutor(24) as ex:
        ks = [k for r in ex.map(_ls, pre) for k in r if 'fast-lc' not in k]
    d = dict(loc=loc, keys=ks); json.dump(d, open(p, 'w')); return d


def sector(k): return int(re.search(r'[/-]s(\d{4})[/-]', k).group(1))
def product(k): return 'spoc' if k.startswith('tess/public/tid') else ('tess-spoc' if 'tess-spoc' in k else 'qlp')


def _fits(k):
    from astropy.io import fits
    os.makedirs(FCACHE, exist_ok=True); f = os.path.join(FCACHE, k.split('/')[-1])
    if not os.path.exists(f):
        for _ in range(3):
            try:
                urllib.request.urlretrieve(B + k, f + f'.part{os.getpid()}'); os.rename(f + f'.part{os.getpid()}', f); break
            except Exception:
                pass
    return fits.open(f)


def cube_lc(tic, s, size=11, pixels=False):
    """3x3 aperture light curve from the FFI cube; returns t (at the star), flux, quality, and (pixels=True) the cutout."""
    os.makedirs(CACHE, exist_ok=True); p = os.path.join(CACHE, f'cut-{tic}-s{s}.npz')
    if not os.path.exists(p):
        import ffi_wcs as FW, tess_cube as TC
        cam, ccd, col, row = coverage(tic)['loc'][str(s)] if str(s) in coverage(tic)['loc'] else coverage(tic)['loc'][s]
        cam, ccd = int(cam), int(ccd); h = size//2
        url = f'{TC.B}tess-s{s:04d}-{cam}-{ccd}-cube.fits'; L = TC.layout(url); T = TC.times(url, L)
        col0, row0 = int(round(col)) - h, int(round(row)) - h; n1, N, ncol, nrow = L['n']

        def r(j):
            a = L['data'] + 4*n1*N*((row0 + j)*ncol + col0)
            return np.frombuffer(TC.get(url, a, a + 4*n1*N*size), '>f4').reshape(size, N, n1)
        with cf.ThreadPoolExecutor(6) as ex: c = np.stack(list(ex.map(r, range(size))))
        w = FW.cube_meta(s, cam, ccd)['wcs']
        np.savez_compressed(p, flux=c[..., 0].astype(np.float32), col0=col0, row0=row0, col=col, row=row, cam=cam, ccd=ccd,
                            crval=[w['CRVAL1'], w['CRVAL2']], **T)
    z = np.load(p); c = z['flux'].astype(float); N = c.shape[2]; ra, dec = STARS[tic][:2]
    t = (z['TSTART'] + z['TSTOP'])/2; q = z['DQUALITY'] if 'DQUALITY' in z.files else np.zeros(N)
    t = t + (bary_delay(t, ra, dec) - bary_delay(t, *z['crval']))
    fin = np.isfinite(c).all(axis=(0, 1)) & np.isfinite(t) & (c.reshape(-1, N).max(axis=0) > 0)
    ok = fin & (q == 0); med = np.nanmedian(c[:, :, ok], axis=2)
    ax, ay = float(z['col']) - int(z['col0']), float(z['row']) - int(z['row0'])
    yy, xx = np.mgrid[0:size, 0:size]
    j = np.argmax(np.where((abs(xx - ax) <= 1.5) & (abs(yy - ay) <= 1.5), med, -1)); py, px = divmod(j, size)
    bkg = np.median(c[med <= np.percentile(med, 33)], axis=0); cb = c - bkg[None, None, :]
    ap3 = cb[py - 1:py + 2, px - 1:px + 2].sum(axis=(0, 1))
    good = ok & np.isfinite(ap3) & (ap3 > 0)
    out = dict(t=t, ap3=ap3, good=good, px=px, py=py, wcs_xy=(ax, ay), med=med, bkg=bkg)
    if pixels: out['cube'] = cb
    return out


def curves(tic, verbose=False):
    os.makedirs(CACHE, exist_ok=True); p = os.path.join(CACHE, f'lc-{tic}.npz')
    if os.path.exists(p):
        z = np.load(p, allow_pickle=True); return z['d'].item()
    import time_offsets as TO
    cov = coverage(tic); ra, dec = STARS[tic][:2]; out = {}
    for k in cov['keys']:
        s, pr = sector(k), product(k)
        try:
            hd = _fits(k); d = hd[1].data; h0 = hd[0].header; names = d.columns.names
        except Exception as e:
            if verbose: print('  failed', k, e)
            continue
        t = np.array(d['TIME'], float); f = np.array(d['SAP_FLUX'], float); q = np.array(d['QUALITY'])
        m = np.isfinite(t) & np.isfinite(f) & (q == 0) & (f > 0)
        meta = dict(key=k, teff=h0.get('TEFF'), rad=h0.get('RADIUS'), tmag=h0.get('TESSMAG'), cam=h0.get('CAMERA'), ccd=h0.get('CCD'))
        if pr == 'qlp':
            try:
                corr = np.array([TO.correction_min(s, x, ra, dec, tic=tic) for x in t[m][::50]])
                corr = np.interp(t[m], t[m][::50], corr)
            except Exception as e:
                corr = np.zeros(m.sum()); meta['clock'] = 'failed ' + str(e)[:60]
            tt = t[m] - corr/1440.0; meta['clock_min'] = float(np.nanmedian(corr))
            if 'SAP_BKG' in names: meta['bkg'] = np.array(d['SAP_BKG'], float)[m]
        else:
            tt = t[m]
            pdc = np.array(d['PDCSAP_FLUX'], float)[m]; meta['pdc'] = pdc/np.nanmedian(pdc) - 1
            h1 = hd[1].header; meta['crowdsap'] = h1.get('CROWDSAP'); meta['flfrcsap'] = h1.get('FLFRCSAP')
        if m.sum() < 100: continue
        out[(s, pr)] = (tt, f[m]/np.median(f[m]) - 1, meta)
    have = {s for s, _ in out}
    for s in sorted(int(x) for x in cov['loc']):
        if s in have: continue
        try:
            c = cube_lc(tic, s); g = c['good']
            if g.sum() < 100: continue
            out[(s, 'cube')] = (c['t'][g], c['ap3'][g]/np.median(c['ap3'][g]) - 1, dict(key='cube', px=int(c['px']), py=int(c['py'])))
        except Exception as e:
            if verbose: print('  cube failed', s, str(e)[:80])
    np.savez_compressed(p, d=np.array(out, dtype=object)); return out


def binned(t, f, width):
    """mean in bins of `width` days (for the 2-min product)"""
    k = np.floor((t - t[0])/width).astype(int); u, inv, n = np.unique(k, return_inverse=True, return_counts=True)
    tb = np.bincount(inv, t)/n; fb = np.bincount(inv, f)/n; return tb[n >= 0.6*np.median(n)], fb[n >= 0.6*np.median(n)]


def best(tic):
    c = curves(tic); out = {}
    for s in sorted({s for s, _ in c}):
        for pr in ('spoc', 'tess-spoc', 'qlp', 'cube'):
            if (s, pr) in c:
                t, f, meta = c[(s, pr)]
                if pr == 'spoc': t, f = binned(t, f, 600/86400.)
                out[s] = (t, f, pr, meta); break
    return out


if __name__ == '__main__':
    import pandas as pd
    rows = []; lines = []
    for tic in STARS:
        cov = coverage(tic); c = curves(tic, verbose=True)
        secs = sorted(int(s) for s in cov['loc'])
        prods = {s: [pr for (ss, pr) in c if ss == s] for s in secs}
        m = next((v[2] for v in c.values() if v[2].get('teff') is not None), {})
        lines.append(f"TIC {tic}: on silicon in sectors {secs}; Teff {m.get('teff')} K, R {m.get('rad')} Rsun, Tmag {m.get('tmag')}")
        for s in secs:
            for pr in prods[s] or ['none']:
                if pr == 'none': rows.append((tic, s, 'none', 0, np.nan, np.nan, np.nan, '')); continue
                t, f, meta = c[(s, pr)]
                rows.append((tic, s, pr, len(t), round(t.min(), 3), round(t.max(), 3), round(np.median(np.diff(t))*1440, 2),
                             round(meta.get('clock_min', 0.0), 3) if pr == 'qlp' else ''))
            lines.append(f"   s{s}: " + ', '.join(f"{pr} ({len(c[(s, pr)][0])} pts)" for pr in prods[s]) if prods[s] else f"   s{s}: no light curve")
    pd.DataFrame(rows, columns='tic sector product n t_first t_last cadence_min qlp_clock_correction_min'.split()).to_csv(os.path.join(HERE, 'coverage.csv'), index=False)
    open(os.path.join(HERE, 'coverage-output.txt'), 'w').write('\n'.join(lines) + '\n'); print('\n'.join(lines))
