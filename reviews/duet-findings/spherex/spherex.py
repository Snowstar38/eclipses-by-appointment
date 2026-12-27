"""SPHEREx images on IRSA's public bucket: the list of exposures with their pointings, and small cutouts around a star.

SPHEREx (NASA, since May 2025) maps the sky in 102 colours from 0.75 to 5.0 um.  Each file is one 2,040 x 2,040 detector image of
113 s through a filter whose colour runs along the detector, stored without compression, so a star's pixels can be read by byte range.
    python3 -I spherex.py index      list every exposure and read its pointing (detector 2), ~10 min; kept in ~/.cache/duet-spherex
"""
import os, re, sys, time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import numpy as np, pandas as pd, urllib3

URL = 'https://nasa-irsa-spherex.s3.amazonaws.com/'
CACHE = os.path.expanduser('~/.cache/duet-spherex/')
os.makedirs(CACHE, exist_ok=True)
_pool = None


def pool():
    global _pool
    if _pool is None:
        ca = os.environ.get('SSL_CERT_FILE') or os.environ.get('REQUESTS_CA_BUNDLE')
        kw = dict(maxsize=64, block=True, timeout=urllib3.Timeout(20, read=60), retries=urllib3.Retry(8, backoff_factor=0.3, status_forcelist=[429, 500, 502, 503, 504]))
        if ca:
            kw['ca_certs'] = ca
        px = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
        _pool = urllib3.ProxyManager(px, num_pools=4, **kw) if px else urllib3.PoolManager(num_pools=4, **kw)
    return _pool


def get(key, a=None, b=None):
    h = {} if a is None else {'Range': f'bytes={a}-{b}'}
    r = pool().request('GET', URL + key, headers=h)
    if r.status not in (200, 206):
        raise IOError(f'{r.status} {key}')
    return r.data


def listing(prefix, delimiter='/'):
    """(sub-folders, keys) under a prefix."""
    out, keys, tok = [], [], None
    while True:
        q = f'?list-type=2&max-keys=1000&prefix={prefix}' + (f'&delimiter={delimiter}' if delimiter else '')
        if tok:
            q += '&continuation-token=' + urllib3.util.url.quote(tok, safe='') if hasattr(urllib3.util.url, 'quote') else '&continuation-token=' + tok.replace('+', '%2B').replace('/', '%2F').replace('=', '%3D')
        t = get(q).decode()
        out += re.findall(r'<CommonPrefixes><Prefix>([^<]+)', t)
        keys += re.findall(r'<Key>([^<]+)', t)
        m = re.search(r'<NextContinuationToken>([^<]+)', t)
        if not m:
            return out, keys
        tok = m.group(1)


def cards(b):
    """FITS header cards of a byte string as a dictionary of numbers and strings."""
    d = {}
    for k in range(0, len(b) - 79, 80):
        c = b[k:k + 80].decode('latin1')
        if c.startswith('END     '):
            d['_end'] = k
            break
        if '=' not in c:
            continue
        n, v = c.split('=', 1)
        n = n.replace('HIERARCH', '').strip()
        v = v.strip()
        v = v[1:].split("'")[0].strip() if v.startswith("'") else v.split('/')[0].strip()
        try:
            v = float(v)
        except ValueError:
            pass
        d.setdefault(n, v)
    return d


WCS = ['CRVAL1', 'CRVAL2', 'PC1_1', 'PC1_2', 'PC2_1', 'PC2_2']
H0, H1 = 2880 + 140 * 80, 2880 + 285 * 80       # the pointing and the clock sit in these cards of most files; the whole header is read where not


def pointing(key):
    try:
        d = cards(get(key, H0, H1 - 1))
        if 'MJD-AVG' not in d or 'CRVAL1' not in d:
            d = cards(get(key, 2880, 2880 + 28800 - 1))
        return [key] + [d.get(k, np.nan) for k in WCS + ['MJD-AVG', 'FINAST', 'X_SC', 'Y_SC', 'Z_SC']]
    except Exception as e:
        return [key] + [np.nan] * 11


def _many(keys):
    with ThreadPoolExecutor(40) as ex:
        return list(ex.map(pointing, keys))


def folders():
    fs = []
    for rel in ('dr1/level2/', 'qr3/level2/'):
        fs += listing(rel)[0]
    with ThreadPoolExecutor(32) as ex:
        return [v for sub, _ in ex.map(listing, fs) for v in sub]


def build(det=2):
    t0 = time.time()
    vs = folders()
    with ThreadPoolExecutor(32) as ex:
        keys = [k for _, ks in ex.map(listing, [f'{v}{det}/' for v in vs]) for k in ks if k.endswith('.fits')]
    print(len(vs), 'folders', len(keys), 'exposures', round(time.time() - t0), 's', flush=True)
    ch = [keys[i:i + 800] for i in range(0, len(keys), 800)]
    rows = []
    with ProcessPoolExecutor(6) as ex:
        for i, r in enumerate(ex.map(_many, ch)):
            rows += r
            if i % 40 == 0:
                print(len(rows), round(time.time() - t0), 's', flush=True)
    d = pd.DataFrame(rows, columns=['key'] + ['ra', 'dec', 'c11', 'c12', 'c21', 'c22', 'mjd', 'finast', 'x', 'y', 'z'])
    d.to_parquet(CACHE + f'index-d{det}.parquet')
    print(d.isna().sum().to_dict(), round(time.time() - t0), 's')



# ---- where a star falls, and its light -------------------------------------------------------------------------------------------
# rotation of each detector against detector 2 (median of 60 exposures; good to 8" rms), columns = +x pixel, +y pixel, axis
REL = {1: [[0.997356, 0.027315, -0.067345], [-0.027326, 0.999626, 0.000811], [0.067343, 0.00103, 0.997729]], 2: np.eye(3).tolist(),
       3: [[0.997273, -0.030024, 0.067423], [0.030014, 0.999549, 0.001157], [-0.067428, 0.00087, 0.997724]],
       4: [[0.997391, 0.025658, -0.067468], [-0.025638, 0.999671, 0.001156], [0.067475, 0.000571, 0.997721]],
       5: [[0.999988, -0.004825, -6.4e-05], [0.004825, 0.999988, 0.000301], [6.3e-05, -0.000301, 1.0]],
       6: [[0.997212, -0.031928, 0.067444], [0.0319, 0.99949, 0.001494], [-0.067458, 0.000656, 0.997722]]}
PIX = np.radians(6.124 / 3600)
CAL = {'swcs': 'dr1/spectral_wcs/cal-swcs-v5-2026-191/%d/spectral_wcs_D%d_spx_cal-swcs-v5-2026-191.fits', 'epsf': 'dr1/epsf/cal-epsf-v1-2026-191/%d/epsf_D%d_spx_cal-epsf-v1-2026-191.fits'}
_c = {}


def calib(kind, det):
    if (kind, det) not in _c:
        from astropy.io import fits
        f = CACHE + f'{kind}-{det}.fits'
        if kind != 'nonfunc':
            if not os.path.exists(f):
                b = get(CAL[kind] % (det, det)); open(f + '.part%d' % os.getpid(), 'wb').write(b); os.replace(f + '.part%d' % os.getpid(), f)
        if kind == 'swcs':
            _c[kind, det] = fits.getdata(f, 1).astype(np.float32)
        else:
            t = fits.open(f)[1].data
            e = np.array(t['EPSF'], float).reshape(441, 33, 33); e /= e.sum((1, 2))[:, None, None] / 25
            _c[kind, det] = (np.array(t['XCENTER'], float), np.array(t['YCENTER'], float), e)
    return _c[kind, det]


_ix = None


def index():
    """the exposures with unit vectors of their pixel axes and boresight"""
    global _ix
    if _ix is None:
        d = pd.read_parquet(CACHE + 'index-d2.parquet'); a, e = np.radians(d.ra.values), np.radians(d.dec.values)
        b = np.c_[np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)]; E = np.c_[-np.sin(a), np.cos(a), 0 * a]; N = np.cross(b, E)
        x = d.c11.values[:, None] * E + d.c21.values[:, None] * N; x /= np.linalg.norm(x, axis=1)[:, None]
        y = d.c12.values[:, None] * E + d.c22.values[:, None] * N; y -= x * (x * y).sum(1)[:, None]; y /= np.linalg.norm(y, axis=1)[:, None]
        _ix = d['key'].values, d.mjd.values, np.stack([x, y, b], 2)
    return _ix


def unit(ra, dec):
    a, e = np.radians(ra), np.radians(dec); return np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])


_earth = None


def bjd(mjd, u):
    """UTC MJD to BTJD(TDB) for a star in direction u"""
    global _earth
    if _earth is None:
        from astropy.time import Time; from astropy.coordinates import get_body_barycentric
        g = np.arange(60700, 61450, .5); p = get_body_barycentric('earth', Time(g, format='mjd', scale='tdb')).xyz.to_value('au').T; _earth = g, p
    g, p = _earth; r = np.stack([np.interp(mjd, g, p[:, i]) for i in range(3)], -1)
    return mjd + 2400000.5 - 2457000 + 69.184 / 86400 + (r @ u) * 499.004784 / 86400


def exposures(ra, dec, margin=8):
    """every image that holds the star: key, detector, rough pixel, wavelength and mid-exposure BTJD"""
    k, mjd, R = index(); u = unit(ra, dec); near = np.flatnonzero(R[:, :, 2] @ u > np.cos(np.radians(7))); s = np.einsum('nij,i->nj', R[near], u); out = []
    for det, M in REL.items():
        q = s @ np.array(M); x = q[:, 0] / q[:, 2] / PIX + 1019.5; y = q[:, 1] / q[:, 2] / PIX + 1019.5
        ok = (q[:, 2] > .9) & (x > margin) & (x < 2039 - margin) & (y > margin) & (y < 2039 - margin); w = calib('swcs', det)
        for i, xx, yy in zip(near[ok], x[ok], y[ok]):
            out.append((k[i].replace('/2/level2', f'/{det}/level2').replace('D2_spx', f'D{det}_spx'), det, xx, yy, w[int(yy + .5), int(xx + .5)], mjd[i]))
    d = pd.DataFrame(out, columns=['key', 'det', 'x', 'y', 'um', 'mjd']); d['t'] = bjd(d.mjd.values, u); return d


def pixel(c, ra, dec):
    """0-based pixel of a sky position with a header's TAN-SIP solution"""
    u = unit(ra, dec); a, e = np.radians(c['CRVAL1']), np.radians(c['CRVAL2']); b = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)]); E = np.array([-np.sin(a), np.cos(a), 0]); N = np.cross(b, E)
    z = u @ b; xi, eta = np.degrees(u @ E / z), np.degrees(u @ N / z); M = np.array([[c['PC1_1'], c['PC1_2']], [c['PC2_1'], c['PC2_2']]]); U, V = np.linalg.solve(M, [xi, eta])
    f = sum(c.get(f'AP_{i}_{j}', 0) * U ** i * V ** j for i in range(4) for j in range(4 - i)); g = sum(c.get(f'BP_{i}_{j}', 0) * U ** i * V ** j for i in range(4) for j in range(4 - i))
    return U + f + c['CRPIX1'] - 1, V + g + c['CRPIX2'] - 1


def psf(det, x, y, X, Y):
    """light of a unit star at (x, y) in the pixels X, Y: the pipeline's effective PSF of that part of the detector"""
    xc, yc, e = calib('epsf', det); i = np.argmin((xc - x) ** 2 + (yc - y) ** 2); g = e[i]; u, v = 16 + 5 * (X - x), 16 + 5 * (Y - y); ok = (u >= 0) & (u < 32) & (v >= 0) & (v < 32)
    a, b = np.clip(u.astype(int), 0, 31), np.clip(v.astype(int), 0, 31); p, q = u - a, v - b
    return np.where(ok, (1 - p) * (1 - q) * g[b, a] + p * (1 - q) * g[b, np.minimum(a + 1, 32)] + (1 - p) * q * g[np.minimum(b + 1, 32), a] + p * q * g[np.minimum(b + 1, 32), np.minimum(a + 1, 32)], 0)


HALF = 6
OMEGA = np.radians(6.124 / 3600) ** 2 * 1e9     # MJy/sr in one pixel to mJy
GAUGE = 28800                                   # the header's end in nearly every file; read from the header itself


def light(a):
    """(key, det, ra, dec) -> x, y, flux [mJy], error, background, chi2, worst pixel's share of the light, offset of the light in pixels"""
    key, det, ra, dec = a; bad = [np.nan] * 12
    try:
        c = cards(get(key, 2880, GAUGE - 1))
        if '_end' not in c: c = cards(get(key, 2880, GAUGE + 8 * 2880 - 1))
        if c.get('L2DQAFLG') != 'Pass': return bad
        g0 = 2880 + (c['_end'] // 2880 + 1) * 2880
        x, y = pixel(c, ra, dec); i, j = int(round(x)), int(round(y))
        if not (HALF <= i < 2040 - HALF and HALF <= j < 2040 - HALF): return bad
        r0 = g0 + 4 * 2040 * (j - HALF); n = 2 * HALF + 1; b = np.frombuffer(get(key, r0, r0 + 4 * 2040 * n - 1), '>f4').reshape(n, 2040)[:, i - HALF:i + HALF + 1].astype(float)
        return [x, y] + fit(b, det, x, y, i, j)
    except Exception:
        return bad


def fit(b, det, x, y, i, j):
    Y, X = np.mgrid[j - HALF:j + HALF + 1, i - HALF:i + HALF + 1]; r = np.hypot(X - x, Y - y); o = b[(r > 3.6) & np.isfinite(b)]
    for _ in range(5):
        m, s = np.median(o), 1.4826 * np.median(np.abs(o - np.median(o))); o = o[np.abs(o - m) < 3 * s]
    m = o.mean(); s = max(s, 1e-4); p = psf(det, x, y, X, Y); k = (r < 2.6) & np.isfinite(b); d = b - m; f = np.nansum((p * d)[k]) / (p[k] ** 2).sum()
    for _ in range(4):                          # weights: background noise, the star's photons and 4% of the model for an imperfect PSF
        v = s ** 2 + (.04 * np.abs(f) * p) ** 2 + .004 * np.abs(f) * p; w = np.where(k, 1 / v, 0); f = np.nansum(w * p * d) / (w * p ** 2).sum()
    z = (d - f * p)[k]; chi = np.nansum(z ** 2 / v[k]) / max(k.sum() - 1, 1); tot = np.nansum(np.clip(d, 0, None)[k]); cx = np.nansum((d * (X - x))[k]) / max(tot, 1e-9); cy = np.nansum((d * (Y - y))[k]) / max(tot, 1e-9)
    ap = []
    for R in (2., 3.):                          # soft-edged apertures, each over the share of the PSF that falls in it
        c = np.clip(R + .5 - r, 0, 1); q = np.isfinite(b); ap.append((c * d)[q].sum() / (c * p)[q].sum() * OMEGA)
    return [f * OMEGA, (w * p ** 2).sum() ** -.5 * OMEGA, m, chi, np.nanmax(np.abs(z)) / max(abs(f), 1e-9), cx, cy] + ap + [s]


COLS = ['px', 'py', 'f', 'e', 'bg', 'chi2', 'worst', 'cx', 'cy', 'a2', 'a3', 'sky']


def _lights(A):
    with ThreadPoolExecutor(32) as ex:
        return list(ex.map(light, A))


def measure(d, workers=8):
    """add the light to a table with key, det, ra, dec"""
    A = list(zip(d.key, d.det, d.ra, d.dec)); ch = [A[i:i + 250] for i in range(0, len(A), 250)]; r = []
    with ProcessPoolExecutor(workers) as ex:
        for q in ex.map(_lights, ch): r += q
    return pd.concat([d.reset_index(drop=True), pd.DataFrame(r, columns=COLS)], axis=1)


if __name__ == '__main__' and sys.argv[1:] == ['index']:
    build()
