"""ZTF DR23 light curves for one position, read from IRSA's public HATS copy on AWS
(s3://ipac-irsa-ztf/contributed/dr23/lc/hats/ztf_dr23_lc-hats, over HTTPS). The catalogue is partitioned by
nested HEALPix (orders 3-7, partition_info.csv); the partition holding the position is found by walking the orders,
and its Parquet file(s) are read with a predicate on objra/objdec, so only the matching row groups are fetched.
lightcurves(ra, dec, radius_arcsec) returns a list of dicts: objectid, filter (g/r/i), ra, dec, sep (arcsec), and
arrays t (HMJD + 2400000.5 - 2457000, i.e. BTJD to within the seconds between heliocentric and barycentric
time), mag, err, with catflags == 0 points only. Cached in
~/.cache/eba-ztf. Needs numpy, pandas, pyarrow, fsspec, aiohttp, astropy-healpix."""
import os, re, json, hashlib, urllib.request
import numpy as np, pandas as pd

ROOT = 'https://ipac-irsa-ztf.s3.amazonaws.com/contributed/dr23/lc/hats/ztf_dr23_lc-hats'
BUCKET = 'https://ipac-irsa-ztf.s3.amazonaws.com/'
CACHE = os.path.expanduser('~/.cache/eba-ztf')
_PI = None


def partitions():
    global _PI
    if _PI is None:
        os.makedirs(CACHE, exist_ok=True); f = os.path.join(CACHE, 'partition_info.csv')
        if not os.path.exists(f):
            urllib.request.urlretrieve(ROOT + '/partition_info.csv', f)
        p = pd.read_csv(f); _PI = {(int(a), int(b)) for a, b in zip(p.Norder, p.Npix)}
    return _PI


def partition(ra, dec):
    from astropy_healpix import HEALPix
    import astropy.units as u
    for k in range(3, 8):
        pix = int(HEALPix(nside=2 ** k, order='nested').lonlat_to_healpix(ra * u.deg, dec * u.deg))
        if (k, pix) in partitions():
            return k, pix
    raise KeyError(f'no partition for {ra} {dec}')


def files(k, pix):
    pre = f'contributed/dr23/lc/hats/ztf_dr23_lc-hats/dataset/Norder={k}/Dir={pix // 10000 * 10000}/Npix={pix}/'
    x = urllib.request.urlopen(BUCKET + '?list-type=2&prefix=' + pre, timeout=60).read().decode()
    return [BUCKET + kk for kk in re.findall(r'<Key>([^<]+\.parquet)</Key>', x)]


def lightcurves(ra, dec, radius=3.0):
    os.makedirs(CACHE, exist_ok=True)
    tag = hashlib.md5(f'{ra:.6f},{dec:.6f},{radius}'.encode()).hexdigest()[:16]
    cf = os.path.join(CACHE, tag + '.npz')
    if os.path.exists(cf):
        return list(np.load(cf, allow_pickle=True)['rows'])
    import pyarrow.parquet as pq, pyarrow.dataset as ds, fsspec
    k, pix = partition(ra, dec)
    dd = radius / 3600; dr = dd / max(np.cos(np.radians(dec)), 1e-3)
    fs = fsspec.filesystem('https')
    rows = []
    for url in files(k, pix):
        with fs.open(url, block_size=2 ** 20) as fh:
            pf = pq.ParquetFile(fh)
            for g in range(pf.num_row_groups):
                st = pf.metadata.row_group(g)
                # skip row groups whose ra/dec statistics exclude the box
                names = [st.column(j).path_in_schema for j in range(st.num_columns)]
                ok = True
                for col, lo, hi in (('objra', ra - dr, ra + dr), ('objdec', dec - dd, dec + dd)):
                    if col in names:
                        s = st.column(names.index(col)).statistics
                        if s is not None and s.has_min_max and (s.max < lo or s.min > hi):
                            ok = False
                if not ok:
                    continue
                pos = pf.read_row_group(g, columns=['objra', 'objdec']).to_pandas()
                m = np.where((np.abs(pos.objdec - dec) < dd) & (np.abs(pos.objra - ra) < dr))[0]
                if not len(m):
                    continue
                # stream the row group in batches: a whole row group's light curves can exceed the memory of a small machine
                tb, off = [], 0
                for bt in pf.iter_batches(batch_size=2000, row_groups=[g], columns=['objectid', 'filterid', 'objra', 'objdec', 'lightcurve']):
                    n = bt.num_rows; mm = m[(m >= off) & (m < off + n)] - off; off += n
                    if len(mm): tb += bt.take(mm).to_pylist()
                    if off > m.max(): break
                for r in tb:
                    lc = r['lightcurve']; t = np.array(lc['hmjd'], float); mag = np.array(lc['mag'], float)
                    err = np.array(lc['magerr'], float); fl = np.array(lc['catflags'])
                    good = (fl == 0) & np.isfinite(t) & np.isfinite(mag) & np.isfinite(err)
                    sep = 3600 * np.hypot((r['objra'] - ra) * np.cos(np.radians(dec)), r['objdec'] - dec)
                    if sep <= radius:
                        rows.append(dict(objectid=r['objectid'], filter='xgri'[r['filterid']], ra=r['objra'], dec=r['objdec'],
                                         sep=sep, t=t[good] + 2400000.5 - 2457000.0, mag=mag[good], err=err[good]))
    np.savez(cf, rows=np.array(rows, dtype=object))
    return rows


if __name__ == '__main__':
    import sys, time
    t0 = time.time(); r = lightcurves(float(sys.argv[1]), float(sys.argv[2]))
    for x in r:
        print(x['objectid'], x['filter'], f"{x['sep']:.2f}\"", len(x['t']), f"{np.median(x['mag']):.3f}" if len(x['mag']) else '-')
    print(f'{time.time() - t0:.0f} s')
