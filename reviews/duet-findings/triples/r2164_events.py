"""R2164 (TIC 97712001, 5.989 d): every TESS eclipse timed one by one, per-sector e cos w and e sin w, the
extra dip at BTJD 2483.84 and its pixel position.  QLP SAP flux from MAST's public bucket (sectors 6, 33, 43-45, 72,
87; no other sector holds the star through s111), quality 0, local linear baseline times a trapezoid (free mid-time,
depth, T14, flat part) per eclipse.  e cos w = pi (t_S - t_P - P/2) / (2P); e sin w = (T14_S - T14_P)/(T14_S + T14_P).
Pixel check: 15x15 cutout of the s43 cube (byte ranges), in-dip minus around-dip difference image.
python3 r2164_events.py  -> r2164-events.csv, r2164-sectors.csv, r2164-events-output.txt"""
import os, sys, io, csv, math, urllib.request
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '2026-12-19-dr4-fold-review', 'scripts'))
import wcsmeta as WM
TIC = 97712001; RA, DEC = 90.21524711625852, 12.621291021688219
P = 5.989396019; T0 = 2602.2703546; PH2 = 0.52211; D = 6.57 / 24      # release ephemeris and secondary phase
SECTORS = (6, 33, 43, 44, 45, 72, 87)
B = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
OUT = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s); OUT.append(s)

def qlp(s):
    t = f'{TIC:016d}'; u = f'{B}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits'
    h = fits.open(io.BytesIO(urllib.request.urlopen(u, timeout=120).read()))
    d = h[1].data; ok = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['QUALITY'] == 0)
    return d['TIME'][ok], d['SAP_FLUX'][ok] / np.nanmedian(d['SAP_FLUX'][ok]), h[0].header['CAMERA']

def trap(x, tc, dep, T14, Tf):
    a = np.abs(x - tc); y = np.ones_like(x); y[a <= Tf / 2] = 1 - dep
    m = (a > Tf / 2) & (a < T14 / 2); y[m] = 1 - dep * (T14 / 2 - a[m]) / max((T14 - Tf) / 2, 1e-5); return y

def fit(t, y, tc, dep0, T140, half):
    w = np.abs(t - tc) < half
    f = lambda p: y[w] - (p[4] + p[5] * (t[w] - p[0])) * trap(t[w], *p[:4])
    r = least_squares(f, [tc, dep0, T140, T140 * 0.3, 1, 0], bounds=([tc - 0.25, 0, 0.05, 0, 0.9, -1], [tc + 0.25, 0.6, 0.5, 0.4, 1.1, 1]))
    s2 = np.sum(r.fun ** 2) / max(w.sum() - 6, 1)
    e = np.sqrt(np.abs(np.diag(np.linalg.pinv(r.jac.T @ r.jac) * s2)))
    return r.x, e, np.std(r.fun)

rows = []; LC = {}
for s in SECTORS:
    t, y, cam = qlp(s); LC[s] = (t, y)
    for kind, off in (('P', 0.0), ('S', PH2)):
        for n in range(int(np.floor((t.min() - T0) / P - off)) - 1, int(np.ceil((t.max() - T0) / P - off)) + 2):
            tc = T0 + (n + off) * P; w = np.abs(t - tc) < 1.5 * D
            nin = np.sum((t > tc - D / 2) & (t < tc)); neg = np.sum((t > tc) & (t < tc + D / 2))
            if w.sum() < 10 or min(nin, neg) < 5 or np.sum(w & (np.abs(t - tc) > 0.8 * D)) < 6: continue
            x, e, rms = fit(t, y, tc, 0.14 if kind == 'P' else 0.05, D, 1.5 * D)
            if not (e[0] * 1440 < 3 and x[1] > 0.04): continue
            rows.append(dict(sector=s, camera=cam, kind=kind, cycle=n, t_mid=round(x[0], 6), oc_min=round((x[0] - tc) * 1440, 2),
                             err_min=round(e[0] * 1440, 2), depth_ppt=round(x[1] * 1e3, 1), T14_h=round(x[2] * 24, 3), rms_ppt=round(rms * 1e3, 2)))
with open(os.path.join(HERE, 'r2164-events.csv'), 'w', newline='') as f:
    W = csv.DictWriter(f, list(rows[0])); W.writeheader(); W.writerows(rows)
say(f'R2164 / TIC {TIC}: {len(rows)} eclipses timed ({sum(r["kind"]=="P" for r in rows)} primary, {sum(r["kind"]=="S" for r in rows)} secondary), O-C against P = {P} d, T0 = {T0}, secondary at phase {PH2}')
say('Largest changes inside one sector (primaries, minutes between consecutive timed cycles):')
for s in SECTORS:
    pr = [r for r in rows if r['sector'] == s and r['kind'] == 'P']
    sc = [r for r in rows if r['sector'] == s and r['kind'] == 'S']
    say(f'  s{s}: primaries ' + ' '.join(f'{r["oc_min"]:+.0f}' for r in pr) + ' | secondaries ' + ' '.join(f'{r["oc_min"]:+.0f}' for r in sc))
# per sector: e cos w from mean S - P, e sin w from durations (sectors at 200 s / 10 min cadence; s6's 30 min smears T14)
sec = []
for s in SECTORS:
    pr = [r for r in rows if r['sector'] == s and r['kind'] == 'P']; sc = [r for r in rows if r['sector'] == s and r['kind'] == 'S']
    if not pr or not sc: continue
    # pair each secondary with the mean of the primaries of the same sector at the nearest cycles
    dt = []
    for r in sc:
        near = sorted(pr, key=lambda q: abs(q['cycle'] - r['cycle']))[:2]
        dt.append(r['oc_min'] - np.mean([q['oc_min'] for q in near]))
    sep = PH2 * P * 1440 - P * 720 + np.median(dt)                   # minutes of t_S - t_P - P/2
    ecw = math.pi * sep / (2 * P * 1440)
    Tp = np.median([r['T14_h'] for r in pr]); Ts = np.median([r['T14_h'] for r in sc]); esw = (Ts - Tp) / (Ts + Tp)
    dp = np.median([r['depth_ppt'] for r in pr]); ds = np.median([r['depth_ppt'] for r in sc])
    tm = np.mean([r['t_mid'] for r in pr + sc])
    sec.append(dict(sector=s, btjd=round(tm, 1), S_minus_P_half_min=round(sep, 1), ecosw=round(ecw, 4), T14_P_h=round(Tp, 3), T14_S_h=round(Ts, 3),
                    esinw=round(esw, 4), e=round(math.hypot(ecw, esw), 4), w_deg=round(math.degrees(math.atan2(esw, ecw)) % 360, 1), depth_P_ppt=dp, depth_S_ppt=ds))
with open(os.path.join(HERE, 'r2164-sectors.csv'), 'w', newline='') as f:
    W = csv.DictWriter(f, list(sec[0])); W.writeheader(); W.writerows(sec)
say('Per sector (s6 durations smeared by 30-min cadence, so its e sin w is not used):')
for r in sec: say('  ' + ', '.join(f'{k} {v}' for k, v in r.items()))
good = [r for r in sec if r['sector'] != 6]
tt = np.array([r['btjd'] for r in good]); ww = np.unwrap(np.radians([r['w_deg'] for r in good]))
A = np.vstack([tt - tt.mean(), np.ones_like(tt)]).T; c, *_ = np.linalg.lstsq(A, ww, rcond=None)
say(f'Apsidal line: w advances {math.degrees(c[0]):.4f} deg/d ({math.degrees(c[0])*365.25:.1f} deg/yr, U = {360/math.degrees(c[0])/365.25:.1f} yr) over BTJD {tt.min():.0f}-{tt.max():.0f}; e {np.mean([r["e"] for r in good]):.3f} (range {min(r["e"] for r in good):.3f}-{max(r["e"] for r in good):.3f})')
# extra dip
t, y = LC[43]; w = (t > 2483.2) & (t < 2484.5)
x, e, rms = fit(t[w], y[w], 2483.85, 0.014, 0.2, 0.65)
say(f'Extra dip, s43: mid BTJD {x[0]:.4f} +- {e[0]:.4f}, depth {x[1]*1e3:.1f} +- {e[1]*1e3:.1f} ppt, T14 {x[2]*24:.2f} +- {e[2]*24:.2f} h, '
    f'inner phase {((x[0]-T0)/P)%1:.3f}; nearest eclipses of the pair {min(abs(x[0]-(T0+(k+o)*P)) for k in range(-25,-15) for o in (0,PH2)):.2f} d away')
# pixels
def cutout(s, cam, ccd, h=7):
    url = f'https://stpubdata.s3.amazonaws.com/tess/public/mast/tess-s{s:04d}-{cam}-{ccd}-cube.fits'
    _, wm = WM.meta((s, cam, ccd))
    hd = {'NAXIS': 2, 'NAXIS1': 2136, 'NAXIS2': 2078, 'CTYPE1': 'RA---TAN-SIP', 'CTYPE2': 'DEC--TAN-SIP'}
    hd.update({k: v for k, v in wm.items() if k not in ('TSTART', 'TSTOP')})
    for p_ in ('A', 'B', 'AP', 'BP'):
        o = [int(k.split('_')[1]) + int(k.split('_')[2]) for k in wm if k.startswith(p_ + '_') and k.count('_') == 2]
        hd[p_ + '_ORDER'] = max(o) if o else 0
    px, py = WCS(hd).all_world2pix([[RA, DEC]], 0)[0]
    d = WM.get(url, 0, 23040); h0, o = WM.parse(d, 0); h1, d1 = WM.parse(d, o)
    n = [int(h1[f'NAXIS{i}']) for i in (1, 2, 3, 4)]; nf = n[1]; xi, yi = int(round(px)), int(round(py))
    img = np.zeros((2 * h + 1, 2 * h + 1, nf), np.float32)
    for j, yy in enumerate(range(yi - h, yi + h + 1)):
        a = d1 + ((yy * n[2] + xi - h) * nf) * 8
        img[j] = np.frombuffer(WM.get(url, a, a + (2 * h + 1) * nf * 8), '>f4').reshape(2 * h + 1, nf, 2)[:, :, 0]
    off2 = d1 + -(-(4 * n[0] * n[1] * n[2] * n[3]) // 2880) * 2880
    d2 = WM.get(url, off2, off2 + 400000); h2, t0 = WM.parse(d2, 0); nrow, rowlen = int(h2['NAXIS2']), int(h2['NAXIS1'])
    cols, off = {}, 0
    for i in range(1, int(h2['TFIELDS']) + 1):
        f_ = h2[f'TFORM{i}']; num = int(''.join(ch for ch in f_ if ch.isdigit()) or 1); ty = f_.strip('0123456789')[0]
        cols[h2[f'TTYPE{i}']] = (off, ty, num); off += WM.SZ[ty] * num
    tab = np.frombuffer(WM.get(url, off2 + t0, off2 + t0 + nrow * rowlen), np.uint8).reshape(nrow, rowlen)
    col = lambda nm: np.frombuffer(tab[:, cols[nm][0]:cols[nm][0] + 8].tobytes(), '>f8').astype(float)
    return img, (col('TSTART') + col('TSTOP')) / 2, px - (xi - h), py - (yi - h)
img, tf, sx, sy = cutout(43, 4, 3)
bk = np.array([np.median(np.sort(img[:, :, i].ravel())[:img[:, :, i].size // 3]) for i in range(img.shape[2])])
im = img - bk[None, None, :]
def dimg(tc, hw=0.07, gap=0.06):
    inn = np.abs(tf - tc) < hw; out = (np.abs(tf - tc) > hw + gap) & (np.abs(tf - tc) < 2 * hw + gap)
    o = np.nanmedian(im[:, :, out], 2); return o - np.nanmedian(im[:, :, inn], 2), o
yy, xx = np.mgrid[:15, :15]; m5 = (np.abs(yy - 7) <= 2) & (np.abs(xx - 7) <= 2)
say(f'Pixels (s43 camera 4 CCD 3 cube; star at cutout x {sx:.2f}, y {sy:.2f}; 21 arcsec/px):')
for lab, tc in (('extra dip', x[0]), ('primary', 2482.478), ('primary', 2476.457), ('secondary', 2479.634)):
    d, o = dimg(tc); wgt = np.clip(d, 0, None) * m5; cx = (wgt * xx).sum() / wgt.sum(); cy = (wgt * yy).sum() / wgt.sum()
    say(f'  {lab} BTJD {tc:.3f}: difference centroid {math.hypot(cx - sx, cy - sy) * 21:.1f} arcsec from the star; 3x3 depth {d[6:9,6:9].sum()/o[6:9,6:9].sum()*1e3:.1f} ppt')
open(os.path.join(HERE, 'r2164-events-output.txt'), 'w').write('\n'.join(OUT) + '\n')
