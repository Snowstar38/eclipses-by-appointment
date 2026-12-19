"""Mid-sector WCS of each FFI cube used in the pixel check (three range requests per cube), cached in wcs.json."""
import sys, os, json, glob, time, urllib.request, concurrent.futures as cf
sys.path.insert(0, '/home/user/work'); sys.path.insert(0, '/home/user/repo/reviews/duet-findings/ffi-pixels'); sys.path.insert(0, '/home/user/repo/reviews/duet-findings/novelty')
import numpy as np
B = 'https://stpubdata.s3.amazonaws.com/tess/public/mast/'
SZ = {'D': 8, 'E': 4, 'J': 4, 'K': 8, 'I': 2, 'L': 1, 'A': 1, 'B': 1}
OUT = '/home/user/data/wcs.json'


def get(url, a, b):
    req = urllib.request.Request(url, headers={'Range': f'bytes={a}-{b - 1}'})
    for k in range(5):
        try: return urllib.request.urlopen(req, timeout=120).read()
        except Exception:
            if k == 4: raise
            time.sleep(1 + k)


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


def meta(key):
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
        for r in (nrow // 2, nrow // 3, 2 * nrow // 3, nrow // 5, 4 * nrow // 5, nrow // 8, 7 * nrow // 8):
            raw = get(url, off2 + t0 + r * rowlen, off2 + t0 + (r + 1) * rowlen)
            w = {}
            for k, (o_, t, num) in cols.items():
                if t in 'DEJKI' and num == 1 and (k.startswith(('CRVAL', 'CRPIX', 'CD', 'A_', 'B_', 'AP_', 'BP_')) or k in ('TSTART', 'TSTOP')):
                    dt = {'D': '>f8', 'E': '>f4', 'J': '>i4', 'K': '>i8', 'I': '>i2'}[t]
                    w[k] = float(np.frombuffer(raw[o_:o_ + SZ[t]], dt)[0])
            if 'CRVAL1' in w and all(np.isfinite(list(w.values()))) and abs(w.get('CD1_1', 0)) > 0: break
        return key, w
    except Exception as ex:
        return key, dict(error=repr(ex)[:200])


if __name__ == '__main__':
    have = json.load(open(OUT)) if os.path.exists(OUT) else {}
    keys = set()
    for p in glob.glob('/home/user/data/pix/*.json'):
        r = json.load(open(p))
        for s in r.get('sectors', []):
            if 'cam' in s: keys.add((s['sector'], s['cam'], s['ccd']))
    todo = [k for k in sorted(keys) if f'{k[0]}-{k[1]}-{k[2]}' not in have or 'CRVAL1' not in have[f'{k[0]}-{k[1]}-{k[2]}'] or not all(np.isfinite(list(have[f'{k[0]}-{k[1]}-{k[2]}'].values())))]
    print(len(keys), 'cubes', len(todo), 'to fetch', flush=True); t0 = time.time()
    with cf.ThreadPoolExecutor(24) as ex:
        for i, (k, w) in enumerate(ex.map(meta, todo)):
            have[f'{k[0]}-{k[1]}-{k[2]}'] = w
            if i % 200 == 0: print(i, f'{time.time() - t0:.0f}s', flush=True)
    json.dump(have, open(OUT, 'w'))
    print('done', sum(1 for v in have.values() if 'error' in v), 'errors', f'{time.time() - t0:.0f}s')
