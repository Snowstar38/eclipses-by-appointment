"""Where a star falls in the TESS full-frame-image cubes, with numpy alone (no astropy, no tess-point).

Each cube on MAST's public bucket (tess/public/mast/tess-sXXXX-C-D-cube.fits, read with novelty/tess_cube.py) carries a
table with one row per cadence holding that FFI's header, including its TAN-SIP WCS (CRVAL, CRPIX, CD, A_/B_ SIP
terms). One row from mid-sector is read per cube and cached. sky2pix applies the gnomonic projection, the CD matrix and
the forward SIP polynomial inverted by fixed-point iteration; locate() tries all 16 camera/CCD cubes of a sector and
keeps those that put the star on the science pixels (columns 52-2083, rows 8-2039, 0-based). span() gives the first and
last cadence start time (BTJD). Checked against centroids of bright catalogue stars in sectors 99-109: 0.1-0.6 px.

    from ffi_wcs import locate, span
    locate(100, ra_deg, dec_deg) -> [(cam, ccd, col, row), ...]
Cache: ~/.cache/eba-tess/wcs."""
import os, sys, json, warnings
import numpy as np
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'novelty'))
import tess_cube as TC

CACHE = os.path.expanduser('~/.cache/eba-tess/wcs')
SZ = {'D': 8, 'E': 4, 'J': 4, 'K': 8, 'I': 2, 'L': 1, 'A': 1, 'B': 1}


def _cols(h):
    cols, off = {}, 0
    for i in range(1, int(h['TFIELDS']) + 1):
        f = h[f'TFORM{i}']; num = int(''.join(ch for ch in f if ch.isdigit()) or 1); t = f.strip('0123456789')[0]
        cols[h[f'TTYPE{i}']] = (off, t, num); off += SZ[t] * num
    return cols


def cube_meta(s, cam, ccd):
    os.makedirs(CACHE, exist_ok=True)
    p = f'{CACHE}/s{s}-{cam}-{ccd}.json'
    if os.path.exists(p): return json.load(open(p))
    url = f'{TC.B}tess-s{s:04d}-{cam}-{ccd}-cube.fits'
    try: L = TC.layout(url)
    except Exception:
        json.dump(None, open(p, 'w')); return None
    h = L['h2']; nrow = int(h['NAXIS2']); rowlen = int(h['NAXIS1']); cols = _cols(h)
    for r in (nrow // 2, nrow // 3, nrow // 5, 2 * nrow // 3, nrow // 8, 7 * nrow // 8):   # some frames carry no WCS
        raw = TC.get(url, L['tab'] + r * rowlen, L['tab'] + (r + 1) * rowlen)
        w = {}
        for k, (o, t, num) in cols.items():
            if t in 'DEJKI' and num == 1:
                dt = {'D': '>f8', 'E': '>f4', 'J': '>i4', 'K': '>i8', 'I': '>i2'}[t]
                w[k] = float(np.frombuffer(raw[o:o + SZ[t]], dt)[0])
        if np.isfinite(w.get('CRVAL1', np.nan)): break
    m = dict(wcs=w, n=L['n'])
    json.dump(m, open(p, 'w')); return m


def span(s, cam, ccd):
    os.makedirs(CACHE, exist_ok=True)
    p = f'{CACHE}/span-s{s}-{cam}-{ccd}.json'
    if os.path.exists(p): return json.load(open(p))
    url = f'{TC.B}tess-s{s:04d}-{cam}-{ccd}-cube.fits'; L = TC.layout(url)
    h = L['h2']; nrow = int(h['NAXIS2']); rowlen = int(h['NAXIS1']); o = _cols(h)['TSTART'][0]
    v = [float(np.frombuffer(TC.get(url, L['tab'] + r * rowlen + o, L['tab'] + r * rowlen + o + 8), '>f8')[0])
         for r in (0, nrow - 1)]
    json.dump(v, open(p, 'w')); return v


def sky2pix(w, ra, dec):
    """0-based (col, row) in the FFI image, or None on the far side of the tangent plane."""
    ra0, de0 = np.radians(w['CRVAL1']), np.radians(w['CRVAL2'])
    a, d = np.radians(ra), np.radians(dec)
    cosc = np.sin(de0) * np.sin(d) + np.cos(de0) * np.cos(d) * np.cos(a - ra0)
    if cosc <= 0: return None
    xi = np.degrees(np.cos(d) * np.sin(a - ra0) / cosc)
    eta = np.degrees((np.cos(de0) * np.sin(d) - np.sin(de0) * np.cos(d) * np.cos(a - ra0)) / cosc)
    U, V = np.linalg.solve([[w['CD1_1'], w['CD1_2']], [w['CD2_1'], w['CD2_2']]], [xi, eta])

    def sip(pre, u, v):
        o = int(w.get(f'{pre}_ORDER', 0)); s = 0.
        for i in range(o + 1):
            for j in range(o + 1 - i):
                s += w.get(f'{pre}_{i}_{j}', 0.) * u ** i * v ** j
        return s
    u, v = U, V
    for _ in range(30):
        u, v = U - sip('A', u, v), V - sip('B', u, v)
    return u + w['CRPIX1'] - 1, v + w['CRPIX2'] - 1


def locate(s, ra, dec):
    out = []
    for cam in (1, 2, 3, 4):
        for ccd in (1, 2, 3, 4):
            m = cube_meta(s, cam, ccd)
            if not m or 'CRVAL1' not in m['wcs']: continue
            p = sky2pix(m['wcs'], ra, dec)
            if p is None or not np.all(np.isfinite(p)): continue
            c, r = p
            if 52 <= c <= 2083 and 8 <= r <= 2039: out.append((cam, ccd, float(c), float(r)))
    return out
