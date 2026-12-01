"""Aperture photometry of one star straight from TESS calibrated full-frame images on MAST's public AWS bucket
(stpubdata), reading only the header block and a band of rows around the star with HTTP range requests; the same
data as ffi_times.py, but whole-sector light curves (for shallow eclipses that need the full baseline).
ffi_lc(ra, dec, sector, cam, ccd, windows) returns BTJD mid-times, background-subtracted aperture flux,
background per pixel and flux-weighted centroid for every FFI whose mid-time falls in one of `windows`
((start, stop) in BTJD). Times are TSTART/TSTOP midpoints from each file's own header, which SPOC barycentres for the CCD's
reference position (CRVAL1, CRVAL2), moved to the star's position (star_minus_ref). Needs numpy, astropy. Cache in ~/.cache/eba-tess/ffi."""
import os, re, json, urllib.request, urllib.parse, concurrent.futures as cf, datetime as dt
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
import warnings
warnings.simplefilter('ignore')

B = 'https://stpubdata.s3.amazonaws.com/'
CACHE = os.path.expanduser('~/.cache/eba-tess/ffi')
NX, NY = 2136, 2078


def get(url, rng=None, tries=4):
    for i in range(tries):
        try:
            rq = urllib.request.Request(url, headers={'Range': f'bytes={rng[0]}-{rng[1]}'} if rng else {})
            d = urllib.request.urlopen(rq, timeout=60).read()
            if rng is None or len(d) == rng[1] - rng[0] + 1:
                return d
        except Exception:
            pass
    return None


def listing(prefix):
    out, tok = [], None
    while True:
        u = B + '?list-type=2&prefix=' + prefix + (('&continuation-token=' + urllib.parse.quote(tok)) if tok else '')
        x = get(u).decode()
        out += re.findall(r'<Key>([^<]+)</Key>', x)
        m = re.search(r'<NextContinuationToken>([^<]+)</NextContinuationToken>', x)
        if not m:
            return out
        tok = m.group(1)


def frames(sector, cam, ccd):
    """all calibrated FFI keys of one sector, camera, CCD (cached listing)"""
    os.makedirs(CACHE, exist_ok=True)
    f = os.path.join(CACHE, f'list-s{sector:04d}-{cam}-{ccd}.json')
    if os.path.exists(f):
        return json.load(open(f))
    days = re.findall(r'<Prefix>([^<]+)</Prefix>', get(B + f'?list-type=2&prefix=tess/public/ffi/s{sector:04d}/&delimiter=/').decode())
    yrs = [d for d in days if d.count('/') == 5]
    dd = []
    for y in yrs:
        dd += [d for d in re.findall(r'<Prefix>([^<]+)</Prefix>', get(B + f'?list-type=2&prefix={y}&delimiter=/').decode()) if d.count('/') == 6]
    with cf.ThreadPoolExecutor(16) as ex:
        ks = [k for r in ex.map(lambda d: listing(d + f'{cam}-{ccd}/'), dd) for k in r if k.endswith('ffic.fits')]
    json.dump(sorted(ks), open(f, 'w'))
    return sorted(ks)


def utc_btjd(k):
    """approximate BTJD of a file from its name (UTC start; good to ~10 min, for window selection only)"""
    s = re.search(r'tess(\d{13})', k).group(1)
    t = dt.datetime.strptime(s, '%Y%j%H%M%S')
    return (t - dt.datetime(2014, 12, 8, 12)).total_seconds() / 86400.0


def header(k):
    """primary and image headers, and the byte offset where the image starts"""
    d = get(B + k, (0, 2880 * 12 - 1))
    h0 = fits.Header.fromstring(d[:2880].decode('ascii'))
    cards = [d[i:i + 80] for i in range(2880, len(d), 80)]
    end = next(i for i, c in enumerate(cards) if c.startswith(b'END '))
    nb = (end // 36 + 1) * 2880
    h1 = fits.Header.fromstring(d[2880:2880 + nb].decode('ascii'))
    return h0, h1, 2880 + nb


def star_minus_ref(t, ra, dec, ra_ref, dec_ref):
    """SPOC barycentres FFI times for the CCD's reference position (CRVAL1, CRVAL2); this is the correction, in days,
    that moves them to the star's own position (geocentric light-time; TESS's offset from Earth changes it by < 0.1 s)"""
    from astropy.time import Time
    from astropy.coordinates import SkyCoord, EarthLocation
    import astropy.units as u
    tt = Time(np.asarray(t) + 2457000.0, format='jd', scale='tdb')
    loc = EarthLocation.from_geocentric(0, 0, 0, unit=u.m)
    a = tt.light_travel_time(SkyCoord(ra, dec, unit='deg'), 'barycentric', location=loc)
    b = tt.light_travel_time(SkyCoord(ra_ref, dec_ref, unit='deg'), 'barycentric', location=loc)
    return (a - b).to(u.day).value


def ffi_lc(ra, dec, sector, cam, ccd, windows, half=7, ap=2.5, ann=(4.5, 7.0), threads=32):
    ks = frames(sector, cam, ccd)
    sel = [k for k in ks if any(a - 0.01 <= utc_btjd(k) <= b + 0.01 for a, b in windows)]
    mid = len(ks) // 2                    # some frames carry no WCS (sector 105 has them): take the nearest that does
    for j in sorted(range(len(ks)), key=lambda i: abs(i - mid)):
        h0, h1, off = header(ks[j])
        if 'CTYPE1' in h1: break
    x, y = WCS(h1).all_world2pix(ra, dec, 0)
    c0, r0 = int(round(float(x))), int(round(float(y)))
    rows = (r0 - half, r0 + half)
    cache = os.path.join(CACHE, f's{sector:04d}-{cam}-{ccd}-{ra:.5f}{dec:+.5f}-h{half}')
    os.makedirs(cache, exist_ok=True)
    yy, xx = np.mgrid[-half:half + 1, -half:half + 1]
    dx, dy = float(x) - c0, float(y) - r0
    rr = np.hypot(xx - dx, yy - dy)
    A, Bk = rr <= ap, (rr >= ann[0]) & (rr <= ann[1])

    def one(k):
        f = os.path.join(cache, k.split('/')[-1].replace('.fits', '.npz'))
        if os.path.exists(f):
            z = np.load(f); return float(z['t']), z['img']
        d = get(B + k, (0, 2879))
        if d is None:
            return None
        hh = fits.Header.fromstring(d.decode('ascii'))
        t = 0.5 * (hh['TSTART'] + hh['TSTOP'])
        b0 = off + (rows[0] * NX) * 4; b1 = off + ((rows[1] + 1) * NX) * 4 - 1
        raw = get(B + k, (b0, b1))
        if raw is None:
            return None
        img = np.frombuffer(raw, '>f4').reshape(-1, NX)[:, c0 - half:c0 + half + 1].astype(float)
        np.savez(f, t=t, img=img)
        return t, img
    with cf.ThreadPoolExecutor(threads) as ex:
        res = [r for r in ex.map(one, sel) if r is not None]
    res.sort(key=lambda r: r[0])
    T, F, BG, CX, CY = [], [], [], [], []
    for t, img in res:
        if not np.isfinite(img[A]).all():
            continue
        bg = np.nanmedian(img[Bk]); fl = np.sum(img[A] - bg)
        w = np.clip(img - bg, 0, None) * A
        T.append(t); F.append(fl); BG.append(bg)
        CX.append(np.sum(w * xx) / np.sum(w)); CY.append(np.sum(w * yy) / np.sum(w))
    T = np.array(T)
    T = T + star_minus_ref(T, ra, dec, h1['CRVAL1'], h1['CRVAL2'])
    return dict(t=T, flux=np.array(F), bkg=np.array(BG), cx=np.array(CX), cy=np.array(CY),
                pix=(float(x), float(y)), n_files=len(sel))
