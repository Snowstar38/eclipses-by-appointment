"""QLP light curves from MAST's public bucket (mast/hlsp/qlp/), read with numpy alone (a minimal FITS BINTABLE
reader). sectors(tic) fetches every sector up to smax that exists (cached in ~/.cache/eba-qlp); read(path) returns
TIME, SAP_FLUX, KSPSAP_FLUX and QUALITY."""
import os, urllib.request, concurrent.futures as cf
import numpy as np
B = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
C = os.path.expanduser('~/.cache/eba-qlp')


def url(s, tic, v=1):
    t = f'{tic:016d}'
    return f'{B}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v{v:02d}_llc.fits'


def fetch(s, tic):
    os.makedirs(C, exist_ok=True); p = f'{C}/{tic}-{s}.fits'
    if os.path.exists(p): return p if os.path.getsize(p) > 0 else None
    for v in (1, 2):                      # sectors 74-79 are on the bucket as v02 only
        try: open(p, 'wb').write(urllib.request.urlopen(url(s, tic, v), timeout=60).read()); return p
        except Exception: pass
    open(p, 'wb').close(); return None


def _hdr(b, off):
    h = {}
    while True:
        blk = b[off:off + 2880]; off += 2880
        for i in range(0, 2880, 80):
            c = blk[i:i + 80].decode('ascii', 'replace')
            if c.startswith('END'): return h, off
            if c[8:10] == '= ':
                v = c[10:].split('/')[0].strip(); h[c[:8].strip()] = v.strip("'").strip() if v.startswith("'") else v


def read(p, cols=('TIME', 'SAP_FLUX', 'KSPSAP_FLUX', 'QUALITY')):
    b = open(p, 'rb').read(); _, o = _hdr(b, 0); h, o = _hdr(b, o)
    nr, rl = int(h['NAXIS2']), int(h['NAXIS1'])
    sz = {'D': 8, 'E': 4, 'J': 4, 'K': 8, 'I': 2, 'L': 1, 'A': 1, 'B': 1}; off = 0; out = {}
    arr = np.frombuffer(b[o:o + nr * rl], np.uint8).reshape(nr, rl)
    for i in range(1, int(h['TFIELDS']) + 1):
        f = h[f'TFORM{i}']; t = f.strip('0123456789')[0]; n = int(''.join(ch for ch in f if ch.isdigit()) or 1)
        if h[f'TTYPE{i}'] in cols and n == 1 and t in 'DEJI':
            out[h[f'TTYPE{i}']] = np.frombuffer(arr[:, off:off + sz[t]].tobytes(), {'D': '>f8', 'E': '>f4', 'J': '>i4', 'I': '>i2'}[t]).astype(float)
        off += sz[t] * n
    return out


def sectors(tic, smax=98):
    with cf.ThreadPoolExecutor(16) as ex: r = list(ex.map(lambda s: (s, fetch(s, tic)), range(1, smax + 1)))
    return [(s, p) for s, p in r if p]
