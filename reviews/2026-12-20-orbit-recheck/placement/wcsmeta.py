"""Mid-sector WCS from the TESS FFI cubes, adapted from the December 19 fold review."""
from ranges import get
import numpy as np
B = 'https://stpubdata.s3.amazonaws.com/tess/public/mast/'
SZ = {'D': 8, 'E': 4, 'J': 4, 'K': 8, 'I': 2, 'L': 1, 'A': 1, 'B': 1}
def parse(d, off):
    h = {}
    while True:
        blk = d[off:off + 2880]; off += 2880
        if len(blk) < 2880: raise ValueError('short')
        end = False
        for i in range(0, 2880, 80):
            c = blk[i:i + 80].decode('ascii', 'replace')
            if c[:8] == 'END     ': end = True
            if c[8:10] == '= ':
                v = c[10:].split('/')[0].strip(); h[c[:8].strip()] = v.strip("'").strip() if v.startswith("'") else v
        if end: break
    return h, off


def meta(key,frames=None):
    s, cam, ccd = key
    url = f'{B}tess-s{s:04d}-{cam}-{ccd}-cube.fits'
    try:
        d = get(url, 0, 23040); h0, o = parse(d, 0); h1, d1 = parse(d, o)
        n = [int(h1[f'NAXIS{i}']) for i in (1, 2, 3, 4)]
        off2 = d1 + -(-(4 * n[0] * n[1] * n[2] * n[3]) // 2880) * 2880
        d2 = get(url, off2, off2 + 400000); h2, t0 = parse(d2, 0)
        nrow, rowlen = int(h2['NAXIS2']), int(h2['NAXIS1'])
        cols, off = {}, 0
        for i in range(1, int(h2['TFIELDS']) + 1):
            f = h2[f'TFORM{i}']; num = int(''.join(ch for ch in f if ch.isdigit()) or 1); t = f.strip('0123456789')[0]
            cols[h2[f'TTYPE{i}']] = (off, t, num); off += SZ[t] * num
        all_w=[]
        for r in frames or (nrow // 2, nrow // 3, 2 * nrow // 3, nrow // 5, 4 * nrow // 5, nrow // 8, 7 * nrow // 8):
            raw = get(url, off2 + t0 + r * rowlen, off2 + t0 + (r + 1) * rowlen)
            w = {}
            for k, (o_, t, num) in cols.items():
                if t in 'DEJKI' and num == 1 and (k.startswith(('CRVAL', 'CRPIX', 'CD', 'A_', 'B_', 'AP_', 'BP_')) or k in ('TSTART', 'TSTOP')):
                    dt = {'D': '>f8', 'E': '>f4', 'J': '>i4', 'K': '>i8', 'I': '>i2'}[t]
                    w[k] = float(np.frombuffer(raw[o_:o_ + SZ[t]], dt)[0])
            # Some cubes include unused fifth-degree SIP columns when
            # the actual polynomial is fourth order.
            for k,v in list(w.items()):
                a=k.split('_')
                if len(a)==3 and a[0] in ('A','B','AP','BP') and not np.isfinite(v):
                    if int(a[1])+int(a[2]) > w.get(a[0]+'_ORDER',np.inf):
                        del w[k]
            if 'CRVAL1' in w and all(np.isfinite(list(w.values()))) and abs(w.get('CD1_1', 0)) > 0:
                if not frames:break
                all_w.append((r,w))
        if frames:return key,all_w
        return key, w
    except Exception as ex:
        return key, dict(error=repr(ex)[:200])
