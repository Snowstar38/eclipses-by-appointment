"""Byte-range cutouts from the TESS FFI cubes on MAST's public AWS bucket (tess/public/mast/tess-sXXXX-C-D-cube.fits).
Cube layout: primary header, then an IMAGE extension of shape (rows 2078, cols 2136, cadences N, 2) in big-endian
float32 (flux, error), then a BINTABLE with one row per cadence (the FFI headers: TSTART, TSTOP, BARYCORR, QUALITY ...)."""
import os, urllib.request, numpy as np

B = 'https://stpubdata.s3.amazonaws.com/tess/public/mast/'
CACHE = os.path.expanduser('~/.cache/eba-tess/cubes')


def get(url, a, b):
    req = urllib.request.Request(url, headers={'Range': f'bytes={a}-{b - 1}'})
    for k in range(4):
        try:
            return urllib.request.urlopen(req, timeout=120).read()
        except Exception:
            if k == 3: raise


def header(url, start):
    cards, off = [], start
    while True:
        blk = get(url, off, off + 2880); off += 2880
        cs = [blk[i:i + 80].decode('ascii', 'replace') for i in range(0, 2880, 80)]
        cards += cs
        if any(c.startswith('END     ') or c.rstrip() == 'END' for c in cs): break
    h = {}
    for c in cards:
        if c[8:10] == '= ':
            v = c[10:].split('/')[0].strip()
            h[c[:8].strip()] = v.strip("'").strip() if v.startswith("'") else v
    return h, off


def layout(url):
    h0, off = header(url, 0)
    h1, d1 = header(url, off)
    n = [int(h1[f'NAXIS{i}']) for i in (1, 2, 3, 4)]
    size = 4 * n[0] * n[1] * n[2] * n[3]
    off2 = d1 + -(-size // 2880) * 2880
    h2, d2 = header(url, off2)
    return dict(h0=h0, n=n, data=d1, h2=h2, tab=d2)


def times(url, L):
    """TSTART, TSTOP, BARYCORR (if present) and QUALITY per cadence from the cube's table."""
    h = L['h2']; nrow = int(h['NAXIS2']); rowlen = int(h['NAXIS1']); nf = int(h['TFIELDS'])
    raw = get(url, L['tab'], L['tab'] + nrow * rowlen)
    sizes = {'D': 8, 'E': 4, 'J': 4, 'K': 8, 'I': 2, 'L': 1, 'A': 1, 'B': 1}
    off, cols = 0, {}
    for i in range(1, nf + 1):
        f = h[f'TFORM{i}']; num = int(''.join(ch for ch in f if ch.isdigit()) or 1); t = f.strip('0123456789')[0]
        cols[h[f'TTYPE{i}']] = (off, t, num); off += sizes[t] * num
    arr = np.frombuffer(raw, np.uint8).reshape(nrow, rowlen)
    out = {}
    for k in ('TSTART', 'TSTOP', 'BARYCORR', 'DQUALITY', 'QUALITY', 'BTC_PIX1', 'BTC_PIX2'):
        if k in cols:
            o, t, num = cols[k]; dt = {'D': '>f8', 'E': '>f4', 'J': '>i4', 'K': '>i8', 'I': '>i2'}[t]
            out[k] = np.frombuffer(arr[:, o:o + sizes[t]].tobytes(), dt).astype(float)
    return out


def cutout(url, L, row0, col0, size):
    """flux and error, shape (size, size, N), for rows row0..row0+size-1 and cols col0..col0+size-1 (0-based)."""
    n1, N, ncol, nrow = L['n']
    if row0 < 0 or col0 < 0 or row0 + size > nrow or col0 + size > ncol:   # off the CCD: a negative byte range would fetch the whole cube
        raise ValueError(f'cutout rows {row0}..{row0 + size - 1}, cols {col0}..{col0 + size - 1} off the {nrow} x {ncol} image')
    out = np.empty((size, size, N, 2), np.float32)
    for j in range(size):
        a = L['data'] + 4 * n1 * N * ((row0 + j) * ncol + col0)
        b = a + 4 * n1 * N * size
        out[j] = np.frombuffer(get(url, a, b), '>f4').reshape(size, N, n1)
    return out[..., 0], out[..., 1]


def cached_cutout(sector, cam, ccd, row0, col0, size, tag):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, f'{tag}-s{sector:04d}-{cam}-{ccd}-r{row0}-c{col0}-n{size}.npz')
    if os.path.exists(p):
        z = np.load(p); return {k: z[k] for k in z.files}
    url = f'{B}tess-s{sector:04d}-{cam}-{ccd}-cube.fits'
    L = layout(url); T = times(url, L)
    f, e = cutout(url, L, row0, col0, size)
    d = dict(flux=f, err=e, **{k: v for k, v in T.items()})
    np.savez_compressed(p, **d)
    return d
