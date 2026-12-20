"""R2502 (TIC 334486349, 13.80 d): eclipse depth and duration in every TESS sector that holds the star, from 3x3-pixel
photometry of the full-frame cubes on MAST's public bucket (byte-range cutouts; per-frame background from the faintest
third of a 15x15 cutout; quality 0).  Sectors 16, 17, 18, 24 (2019-20), 57, 60 (2022), 74, 77, 78 (2024), 84 (2024); no cube
from sector 85 to 111 holds the star.  Each eclipse: trapezoid with free mid-time,
depth, T14 and flat part.  Impact parameter in units of a: (pi T14 / P)^2 = rho^2 - c^2, rho = (R1+R2)/a from the longest T14 (c ~ 0 there).
python3 r2502_band.py -> r2502-band.csv, r2502-band-output.txt"""
import os, sys, csv, math
import numpy as np
from astropy.wcs import WCS
from astropy.time import Time
from scipy.optimize import least_squares
from scipy.ndimage import median_filter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '2026-12-19-dr4-fold-review', 'scripts'))
import wcsmeta as WM
RA, DEC = 330.8773176482457, 64.11380691053532
P = 13.801377756; T0 = 3137.4152398; PH2 = 0.44670; D = 9.95 / 24
CUBES = [(16, 2, 4), (17, 3, 1), (18, 3, 4), (24, 4, 2), (57, 3, 2), (60, 2, 4), (74, 1, 4), (77, 4, 1), (78, 4, 2), (84, 3, 2)]
OUT = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)
def cutout(s, cam, ccd, h=7):
    url = f'https://stpubdata.s3.amazonaws.com/tess/public/mast/tess-s{s:04d}-{cam}-{ccd}-cube.fits'
    _, wm = WM.meta((s, cam, ccd))
    hd = {'NAXIS': 2, 'NAXIS1': 2136, 'NAXIS2': 2078, 'CTYPE1': 'RA---TAN-SIP', 'CTYPE2': 'DEC--TAN-SIP'}
    hd.update({k: v for k, v in wm.items() if k not in ('TSTART', 'TSTOP')})
    for p_ in ('A', 'B', 'AP', 'BP'):
        o = [int(k.split('_')[1]) + int(k.split('_')[2]) for k in wm if k.startswith(p_ + '_') and k.count('_') == 2]; hd[p_ + '_ORDER'] = max(o) if o else 0
    px, py = WCS(hd).all_world2pix([[RA, DEC]], 0, quiet=True)[0]
    d = WM.get(url, 0, 23040); h0, o = WM.parse(d, 0); h1, d1 = WM.parse(d, o)
    n = [int(h1[f'NAXIS{i}']) for i in (1, 2, 3, 4)]; nf = n[1]; xi, yi = int(round(px)), int(round(py))
    img = np.zeros((2 * h + 1, 2 * h + 1, nf), np.float32)
    for j, yy in enumerate(range(yi - h, yi + h + 1)):
        a = d1 + ((yy * n[2] + xi - h) * nf) * 8
        img[j] = np.frombuffer(WM.get(url, a, a + (2 * h + 1) * nf * 8), '>f4').reshape(2 * h + 1, nf, 2)[:, :, 0]
    off2 = d1 + -(-(4 * n[0] * n[1] * n[2] * n[3]) // 2880) * 2880
    d2 = WM.get(url, off2, off2 + 400000); h2, t0_ = WM.parse(d2, 0); nrow, rowlen = int(h2['NAXIS2']), int(h2['NAXIS1'])
    cols, off = {}, 0
    for i in range(1, int(h2['TFIELDS']) + 1):
        f_ = h2[f'TFORM{i}']; num = int(''.join(ch for ch in f_ if ch.isdigit()) or 1); ty = f_.strip('0123456789')[0]
        cols[h2[f'TTYPE{i}']] = (off, ty, num); off += WM.SZ[ty] * num
    tab = np.frombuffer(WM.get(url, off2 + t0_, off2 + t0_ + nrow * rowlen), np.uint8).reshape(nrow, rowlen)
    col = lambda nm, dt='>f8', sz=8: np.frombuffer(tab[:, cols[nm][0]:cols[nm][0] + sz].tobytes(), dt).astype(float)
    tf = (col('TSTART') + col('TSTOP')) / 2; qf = col('DQUALITY', '>i4', 4) if 'DQUALITY' in cols else np.zeros(nrow)
    ok = np.isfinite(tf) & (qf == 0) & np.all(np.isfinite(img), axis=(0, 1))
    img = img[:, :, ok]; tf = tf[ok]
    bk = np.array([np.median(np.sort(img[:, :, i].ravel())[:img[:, :, i].size // 3]) for i in range(img.shape[2])])
    f = (img - bk[None, None, :])[h - 1:h + 2, h - 1:h + 2].sum((0, 1))
    return tf, f / np.median(f), float(np.median(f))
def trap(x, tc, dep, T14, Tf):
    a = np.abs(x - tc); z = np.ones_like(x); z[a <= Tf / 2] = 1 - dep; m = (a > Tf / 2) & (a < T14 / 2)
    z[m] = 1 - dep * (T14 / 2 - a[m]) / max((T14 - Tf) / 2, 1e-5); return z
rows = []; sect = []
for s, cam, ccd in CUBES:
    t, f, lev = cutout(s, cam, ccd)
    yr = Time(t.mean() + 2457000, format='jd').decimalyear
    evs = []
    for k, off in (('P', 0.0), ('S', PH2)):
        for n in range(int((t.min() - T0) / P - off) - 1, int((t.max() - T0) / P - off) + 2):
            tc = T0 + (n + off) * P; w = np.abs(t - tc) < 1.6 * D
            if w.sum() < 12 or min(np.sum((t > tc - D / 2) & (t < tc)), np.sum((t > tc) & (t < tc + D / 2))) < 4: continue
            r = least_squares(lambda p: f[w] - (p[4] + p[5] * (t[w] - p[0])) * trap(t[w], *p[:4]), [tc, 0.1, D, D * 0.3, 1, 0],
                              bounds=([tc - 0.2, 0, 0.1, 0, 0.8, -1], [tc + 0.2, 0.8, 0.6, 0.5, 1.2, 1]))
            wide = np.abs(t - tc) < 1.0; flat = np.std(f[wide]) * 1e3
            evs.append(dict(sector=s, kind=k, cycle=n, t_pred=round(tc, 4), t_fit=round(r.x[0], 5), depth_ppt=round(r.x[1] * 1e3, 1),
                            T14_h=round(r.x[2] * 24, 3), rms_within_1d_ppt=round(flat, 2)))
    rows += evs
    r_ = f / median_filter(f, max(int(0.5 / np.median(np.diff(t))) | 1, 3), mode='nearest') - 1
    wb = max(int(round(0.125 / np.median(np.diff(t)))), 2); cs = np.convolve(r_, np.ones(wb) / wb, mode='same')
    i = np.argmin(cs[wb:-wb]) + wb
    dP = [e['depth_ppt'] for e in evs if e['kind'] == 'P']; dS = [e['depth_ppt'] for e in evs if e['kind'] == 'S']
    TP = [e['T14_h'] for e in evs if e['kind'] == 'P']; TS = [e['T14_h'] for e in evs if e['kind'] == 'S']
    sect.append(dict(sector=s, year=round(yr, 2), level=round(lev), n_P=len(dP), n_S=len(dS), depth_P=np.median(dP) if dP else np.nan,
                     depth_S=np.median(dS) if dS else np.nan, T14_P=np.median(TP) if TP else np.nan, T14_S=np.median(TS) if TS else np.nan,
                     rms=round(float(1e3 * np.std(r_)), 2), deepest_3h=round(float(1e3 * cs[i]), 2), deepest_at=round(float(t[i]), 2)))
with open(os.path.join(HERE, 'r2502-band.csv'), 'w', newline='') as fo:
    W = csv.DictWriter(fo, list(rows[0])); W.writeheader(); W.writerows(rows)
say('R2502 / TIC 334486349: 3x3-pixel cube photometry, per sector (medians of the predicted eclipses):')
for r in sect:
    say(f"  s{r['sector']} ({r['year']}): flux level {r['level']}, P {r['n_P']} x {r['depth_P']:.1f} ppt / {r['T14_P']:.2f} h, "
        f"S {r['n_S']} x {r['depth_S']:.1f} ppt / {r['T14_S']:.2f} h; sector rms {r['rms']} ppt, deepest 3-h box {r['deepest_3h']} ppt at BTJD {r['deepest_at']}")
ecl = [r for r in sect if r['depth_P'] > 20 and r['level'] > 0.5 * np.median([q['level'] for q in sect])]
say('Sectors kept (flux level within a factor 2 of the median): ' + ', '.join(str(r['sector']) for r in ecl))
yy = np.array([r['year'] for r in ecl]); TP = np.array([r['T14_P'] for r in ecl]); dP = np.array([r['depth_P'] for r in ecl]); rat = np.array([r['depth_S'] / r['depth_P'] for r in ecl])
TS = np.array([r['T14_S'] for r in ecl])
for nm, v in (('T14_P (h)', TP), ('T14_S (h)', TS), ('primary depth (ppt)', dP), ('secondary/primary depth', rat)):
    g = np.isfinite(v); c = np.polyfit(yy[g], v[g], 1); say(f'  {nm}: {v[g][0]:.3f} ({yy[g][0]}) to {v[g][-1]:.3f} ({yy[g][-1]}), linear trend {c[0]:+.4f} per year')
open(os.path.join(HERE, 'r2502-band-output.txt'), 'w').write('\n'.join(OUT) + '\n')
