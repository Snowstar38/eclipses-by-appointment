"""Primary-eclipse times from TESS SPOC full-frame images on MAST's public AWS bucket (stpubdata), for sectors
that have no light-curve product yet (2025-26 sectors run to s110 as raw FFIs, while SPOC two-minute ends at s108
and QLP/TESS-SPOC earlier).
Method: tess-point gives camera and CCD; the S3 listing gives every 200-s calibrated FFI (ffic) of that CCD; only
frames within +-0.35 d of a predicted primary are read, and from each only a 15 x 15 pixel cutout, by two HTTP
range requests (the headers, then the rows needed). The target pixel comes from the frame's WCS (tess-point when
the WCS is missing) and is refined by a centroid on the median image. Photometry: 1.5-pixel aperture minus the
median of pixels beyond 5 pixels. Times: TSTART/TSTOP midpoint minus the header BARYCORR (that difference steps by
199.9999 s in every sector used here, so the header correction varies frame to frame as it should), plus the
barycentric correction recomputed for the target from the geocentre (TESS stays within 1.3 light-seconds of it).
Each event is fitted with a symmetric profile 1 - D{1 - [1 - exp(1 - cosh((t - t0)/d))]^G} (shape d, G shared
by the sector's events) times a linear baseline; errors from the Jacobian scaled by the residual rms.
Validation: sector 89 for R423 and R371, where Fable 5's QLP template times exist (timing/etv4-times.csv).
Writes timing/ffi-times.csv; print goes to timing/ffi-times-output.txt.
Needs numpy, scipy, astropy, tess-point. Run from the repository root (network; cutouts cached in ~/.cache/eba-ffi).
usage: python3 reviews/duet-findings/timing/ffi_times.py [RID ...]"""
import time, os, re, sys, json, urllib.request, urllib.parse, datetime as dt, warnings, concurrent.futures as cf
import numpy as np, pandas as pd
from scipy.optimize import least_squares
from astropy.io import fits
from astropy.wcs import WCS
from astropy.time import Time
from astropy.coordinates import SkyCoord, EarthLocation, solar_system_ephemeris
import astropy.units as u
from tess_stars2px import tess_stars2px_function_entry as t2p
warnings.filterwarnings('ignore')
B = 'https://stpubdata.s3.amazonaws.com/'
CACHE = os.path.expanduser('~/.cache/eba-ffi'); OUT = 'reviews/duet-findings/timing/'
SYS = {}   # rid: (tic, ra, dec, [sectors to time])
acc = pd.read_csv('accepted-systems.csv').set_index('review_id')
JOBS = {'R423': [89, 109, 110], 'R371': [89, 110], 'R596': [8, 35, 62, 89, 99, 109, 110], 'R1850': [93, 100]}


def ephem(rid):
    """linear ephemeris for the windows, from the times already in the repository"""
    e = pd.read_csv(OUT + 'etv4-times.csv'); g = e[e.rid == rid]
    if len(g):
        P, T0 = np.polyfit(g.cycle, g.t_mid_btjd, 1); return P, T0
    s = pd.read_csv(OUT + 'ruwe-all-sectors-events.csv'); g = s[(s.review_id == rid) & (s.kind == 'pri')]
    if len(g):
        P, T0 = np.polyfit(g.cycle, g.btjd, 1); return P, T0
    x = f'reviews/duet-findings/expanded-search/{rid.lower()}-all-sectors-times.csv'
    if os.path.exists(x):
        g = pd.read_csv(x); g = g[g.kind == 'pri']; P, T0 = np.polyfit(g.cycle, g.btjd, 1); return P, T0
    s = pd.read_csv(OUT + 'etv-events.csv'); g = s[s.tic.astype(str) == str(int(acc.loc[rid, 'tic']))]
    P, T0 = np.polyfit(g.cycle, g.t_mid, 1); return P, T0


def get(k, a, b):
    err = None
    for _ in range(6):
        try:
            d = urllib.request.urlopen(urllib.request.Request(B + k, headers={'Range': f'bytes={a}-{b}'}), timeout=60).read()
            if len(d) == b - a + 1: return d
            if len(d) > b: return d[a:b + 1]
            err = IOError('short read')
        except Exception as x:
            err = x
    raise err


def listing(sec, cam, ccd):
    f = os.path.join(CACHE, f'list-s{sec}-{cam}-{ccd}.json')
    if os.path.exists(f): return json.load(open(f))
    def rd(u):
        for i in range(5):
            try: return urllib.request.urlopen(B + u, timeout=60).read().decode()
            except Exception:
                if i == 4: raise
                time.sleep(3 * (i + 1))
    years = re.findall(r'<Prefix>([^<]+/\d{4}/)</Prefix>', rd(f'?list-type=2&prefix=tess/public/ffi/s{sec:04d}/&delimiter=/'))
    days = [d for y in years for d in re.findall(r'<Prefix>([^<]+/\d{3}/)</Prefix>', rd(f'?list-type=2&prefix={y}&delimiter=/'))]
    out = []
    for d in days:
        tok = None
        while True:
            x = rd(f'?list-type=2&prefix={d}{cam}-{ccd}/' + (f'&continuation-token={urllib.parse.quote(tok)}' if tok else ''))
            out += [k for k in re.findall(r'<Key>([^<]+)</Key>', x) if k.endswith('ffic.fits')]
            m = re.search(r'<NextContinuationToken>([^<]+)<', x)
            if not m: break
            tok = m.group(1)
    os.makedirs(CACHE, exist_ok=True); json.dump(out, open(f, 'w')); return out


def ftime(k):
    d = dt.datetime.strptime(re.search(r'tess(\d{13})-', k).group(1), '%Y%j%H%M%S')
    return (d - dt.datetime(2000, 1, 1, 12)) / dt.timedelta(days=1) + 2451545.0 - 2457000 + 69 / 86400


def hdr(k):
    d = get(k, 0, 28799); cards = [d[i:i + 80].decode('ascii', 'replace') for i in range(0, len(d), 80)]
    ends = [i for i, c in enumerate(cards) if c.startswith('END ')]
    st2 = ((ends[0] + 1) * 80 + 2879) // 2880 * 2880 // 80; e2 = [i for i in ends if i >= st2][0]
    return fits.Header.fromstring(''.join(cards[st2:e2 + 1])), ((e2 + 1) * 80 + 2879) // 2880 * 2880


def cutout(rid, sec, cam, ccd, col, row, wins, H=7, ra=None, dec=None, tag=''):
    f = os.path.join(CACHE, f'{rid}-s{sec}{tag}.npz')
    if os.path.exists(f): return np.load(f)
    keys = [k for k in listing(sec, cam, ccd) if any(a <= ftime(k) <= b for a, b in wins)]
    h0, _ = hdr(keys[0])
    if str(h0.get('CTYPE1', '')).startswith('RA'):
        x, y = WCS(h0).all_world2pix([[acc.loc[rid, 'ra_deg'] if ra is None else ra, acc.loc[rid, 'dec_deg'] if dec is None else dec]], 0)[0]
    else:
        x, y = col - 1, row - 1
    xi, yi = int(round(x)), int(round(y)); NX = h0['NAXIS1']
    r0, r1, c0, c1 = max(yi - H, 0), yi + H, max(xi - H, 0), xi + H

    def one(k):
        h, off = hdr(k)
        raw = np.frombuffer(get(k, off + r0 * NX * 4, off + (r1 + 1) * NX * 4 - 1), '>f4').reshape(r1 - r0 + 1, NX)[:, c0:c1 + 1]
        return 0.5 * (h['TSTART'] + h['TSTOP']), h['BARYCORR'], raw.astype(np.float32)
    with cf.ThreadPoolExecutor(48) as ex:
        R = list(ex.map(one, keys))
    np.savez_compressed(f, t=np.array([r[0] for r in R]), bc=np.array([r[1] for r in R]), im=np.array([r[2] for r in R]),
                        x=x - c0, y=y - r0, n_listed=len(listing(sec, cam, ccd)))
    return np.load(f)


def photometry(d, R=1.5):
    t, bc, im = d['t'], d['bc'], d['im']; o = np.argsort(t); t, bc, im = t[o], bc[o], im[o]
    yy, xx = np.mgrid[:im.shape[1], :im.shape[2]]; med = np.nanmedian(im, 0); x, y = float(d['x']), float(d['y'])
    for _ in range(3):
        w = np.clip(med - np.median(med), 0, None) * (np.hypot(xx - x, yy - y) < 2.5)
        x, y = (w * xx).sum() / w.sum(), (w * yy).sum() / w.sum()
    r = np.hypot(xx - x, yy - y)
    fl = (im[:, r <= R] - np.median(im[:, r > 5], axis=1)[:, None]).sum(1); ok = np.isfinite(fl)
    return t[ok], bc[ok], fl[ok] / np.median(fl[ok])


def bary(tsc, ra, dec):
    with solar_system_ephemeris.set('builtin'):
        return Time(tsc + 2457000, format='jd', scale='tdb').light_travel_time(
            SkyCoord(ra * u.deg, dec * u.deg), kind='barycentric', location=EarthLocation.from_geocentric(0, 0, 0, unit=u.m)).to(u.day).value


def prof(p, t, d, G):
    t0, a, b, D = p
    return (a + b * (t - t0)) * (1 - D * (1 - (1 - np.exp(1 - np.cosh((t - t0) / d))) ** G))


def fit_events(ev):
    def res(q):
        return np.concatenate([prof(q[2 + 4 * i:6 + 4 * i], t, q[0], q[1]) - f for i, (t, f) in enumerate(ev)])
    q0 = [0.04, 1.0] + [v for t, f in ev for v in (t[np.argmin(f)], 1.0, 0.0, 1 - f.min())]
    r = least_squares(res, q0, x_scale='jac'); s2 = np.sum(r.fun ** 2) / (len(r.fun) - len(q0))
    return r.x, np.sqrt(np.diag(np.linalg.pinv(r.jac.T @ r.jac) * s2)), np.sqrt(s2)



if __name__ == '__main__':
    rows = []
    for rid in (sys.argv[1:] or JOBS):
        ra, dec = acc.loc[rid, 'ra_deg'], acc.loc[rid, 'dec_deg']; P, T0 = ephem(rid)
        tp = t2p(0, ra, dec); pos = {int(s): (int(c), int(k), cp, rp) for s, c, k, cp, rp in zip(tp[3], tp[4], tp[5], tp[6], tp[7])}
        for sec in JOBS.get(rid, []):
            cam, ccd, cp, rp = pos[sec]
            lo, hi = ftime(listing(sec, cam, ccd)[0]) - 1, ftime(listing(sec, cam, ccd)[-1]) + 1
            E = np.arange(np.ceil((lo - T0) / P), np.floor((hi - T0) / P) + 1)
            d = cutout(rid, sec, cam, ccd, cp, rp, [(T0 + P * e - 0.35, T0 + P * e + 0.35) for e in E])
            t, bc, fl = photometry(d); tsc = t - bc; tb = tsc + bary(tsc, ra, dec)
            steps = np.diff(tsc) * 86400; steps = steps[steps < 1.5 * np.median(steps)]
            cyc = np.round((tb - T0) / P); ev, ce = [], []
            for e in np.unique(cyc):
                m = (cyc == e) & (np.abs(tb - (T0 + P * e)) < 0.35)
                if m.sum() < 0.5 * 0.7 * 86400 / np.median(np.diff(tsc) * 86400): continue
                k = m & (np.abs(fl - np.median(fl[m])) < 0.3); ev.append((tb[k], fl[k])); ce.append(int(e))
            for _ in range(3):   # drop events without points on both sides of mid-eclipse, or with outlying errors
                p, pe, rms = fit_events(ev)
                good = [i for i, (tt, _) in enumerate(ev) if np.sum((tt > p[2 + 4 * i] - 2 * p[0]) & (tt < p[2 + 4 * i])) >= 4
                        and np.sum((tt < p[2 + 4 * i] + 2 * p[0]) & (tt > p[2 + 4 * i])) >= 4 and pe[2 + 4 * i] < 5 * np.median(pe[2::4])]
                if len(good) == len(ev): break
                ev = [ev[i] for i in good]; ce = [ce[i] for i in good]
            print(f'{rid} s{sec} cam {cam} ccd {ccd}: {len(d["t"])} frames read of {int(d["n_listed"])}; spacecraft-time step '
                  f'{np.median(steps):.5f} s (spread {np.ptp(steps):.5f}); target minus header barycentric correction '
                  f'{np.median((tb - t) * 86400):+.1f} s; shape d = {p[0]:.4f} d, G = {p[1]:.2f}; rms {rms:.4f}')
            for i, e in enumerate(ce):
                rows.append(dict(rid=rid, sector=sec, cycle=e, t_mid_btjd=round(p[2 + 4 * i], 6), err_s=round(pe[2 + 4 * i] * 86400, 1),
                                 depth=round(p[5 + 4 * i], 4), n_frames=int(np.sum(np.abs(ev[i][0] - p[2 + 4 * i]) < 0.35))))
    out = pd.DataFrame(rows); out.to_csv(OUT + 'ffi-times.csv', index=False)
    e4 = pd.read_csv(OUT + 'etv4-times.csv')
    v = out.merge(e4[['rid', 'sector', 'cycle', 't_mid_btjd', 'err_s']], on=['rid', 'sector', 'cycle'], suffixes=('', '_qlp'))
    for rid, g in v.groupby('rid'):
        dd = (g.t_mid_btjd - g.t_mid_btjd_qlp) * 86400
        print(f'validation {rid} s89, FFI minus QLP template times: ' + ', '.join(f'{x:+.0f}' for x in dd) + f' s; mean {dd.mean():+.1f} '
              f'+- {dd.std(ddof=1) / np.sqrt(len(dd)):.1f} s (FFI errors {g.err_s.median():.0f} s, QLP {g.err_s_qlp.median():.0f} s)')
    print(out.to_string(index=False))
