"""R2593 (TIC 401682856, 6.1307 d): its eclipse-time scatter is a neighbour's 0.3996-d variability in the QLP
aperture, not a third body.  QLP SAP flux (sectors 8, 9, 35, 36, 62, 63, 89, 90 from MAST's public bucket), quality 0;
per sector a degree-5 trend and two harmonics of a free frequency near 2.50/d fitted outside the eclipses; every
eclipse timed by a trapezoid before and after the wave is taken out.  Pixels: 15x15 cutout of the sector-89 cube
(byte ranges); per pixel, the amplitude of the 2.5026/d signal outside eclipses and the primary-eclipse depth, each
over the pixel's own flux.  python3 r2593_neighbour_wave.py -> r2593-neighbour-wave-output.txt"""
import os, sys, io, math, urllib.request
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from scipy.optimize import least_squares
from scipy.ndimage import median_filter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '2026-12-19-dr4-fold-review', 'scripts'))
import wcsmeta as WM
TIC = 401682856; RA, DEC = 135.7675492010032, -48.39864558588369
P = 6.130745251; T0 = 4070.7399023; PH2 = 0.51827; D = 8.64 / 24
OUT = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s); OUT.append(s)
def qlp(s):
    t = f'{TIC:016d}'
    u = f'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits'
    d = fits.open(io.BytesIO(urllib.request.urlopen(u, timeout=120).read()))[1].data
    ok = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['QUALITY'] == 0)
    return d['TIME'][ok], d['SAP_FLUX'][ok] / np.nanmedian(d['SAP_FLUX'][ok])
def trap(x, tc, dep, T14, Tf):
    a = np.abs(x - tc); z = np.ones_like(x); z[a <= Tf / 2] = 1 - dep; m = (a > Tf / 2) & (a < T14 / 2)
    z[m] = 1 - dep * (T14 / 2 - a[m]) / max((T14 - Tf) / 2, 1e-5); return z
def oot(t, pad=0.1):
    m = np.ones(len(t), bool)
    for ph in (0, PH2):
        n = np.round((t - T0) / P - ph); m &= np.abs(t - (T0 + (n + ph) * P)) > 0.75 * D + pad
    return m
res = {'raw': [], 'wave removed': []}
for s in (8, 9, 35, 36, 62, 63, 89, 90):
    t, y = qlp(s); m = oot(t)
    tr = np.polyval(np.polyfit(t[m] - t.mean(), y[m], 5), t - t.mean())
    wave = lambda p, tt: sum(p[1 + 2 * k] * np.sin(2 * np.pi * (k + 1) * p[0] * tt) + p[2 + 2 * k] * np.cos(2 * np.pi * (k + 1) * p[0] * tt) for k in range(2))
    r = least_squares(lambda p: (y[m] / tr[m] - 1) - wave(p, t[m]), [2.502, 0.003, 0.003, 0, 0])
    yc = y / tr - wave(r.x, t)
    say(f's{s}: wave {r.x[0]:.4f}/d ({1/r.x[0]:.5f} d), semi-amplitude {1e3*math.hypot(r.x[1], r.x[2]):.1f} ppt; out-of-eclipse rms {1e3*np.std(y[m]/tr[m]-1):.2f} -> {1e3*np.std(yc[m]-1):.2f} ppt')
    for kind, off in (('P', 0), ('S', PH2)):
        for n in range(int(np.floor((t.min() - T0) / P - off)) - 1, int(np.ceil((t.max() - T0) / P - off)) + 2):
            tc = T0 + (n + off) * P; w = np.abs(t - tc) < 1.5 * D
            if w.sum() < 10 or min(np.sum((t > tc - D / 2) & (t < tc)), np.sum((t > tc) & (t < tc + D / 2))) < 5: continue
            for lab, yy in (('raw', y / tr), ('wave removed', yc)):
                rr = least_squares(lambda p: yy[w] - (p[4] + p[5] * (t[w] - p[0])) * trap(t[w], *p[:4]), [tc, 0.03, D, D * 0.3, 1, 0],
                                   bounds=([tc - 0.3, 0, 0.1, 0, 0.9, -1], [tc + 0.3, 0.2, D * 1.6, D, 1.1, 1]))
                res[lab].append((s, kind, (rr.x[0] - tc) * 1440, rr.x[2] * 24))
for lab in res:
    o = np.array([x[2] for x in res[lab]]); T = np.array([x[3] for x in res[lab]])
    say(f'{lab}: {len(o)} eclipses, O-C rms {np.std(o):.1f} min (MAD {1.4826*np.median(np.abs(o-np.median(o))):.1f}), T14 spread {np.std(T):.2f} h')
    for s in sorted(set(x[0] for x in res[lab])): say(f'  s{s} ' + ' '.join(f'{x[1]}{x[2]:+.0f}' for x in res[lab] if x[0] == s))
s, cam, ccd, h = 89, 3, 1, 7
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
bk = np.array([np.median(np.sort(img[:, :, i].ravel())[:img[:, :, i].size // 3]) for i in range(nf)])
im = (img - bk[None, None, :])[:, :, ok]; tf = tf[ok]
near = oot(tf); n0 = np.round((tf - T0) / P); prim = np.abs(tf - (T0 + n0 * P)) < 0.25 * D
X = np.vstack([np.sin(2 * np.pi * 2.5026 * tf), np.cos(2 * np.pi * 2.5026 * tf)]).T
A = np.zeros(im.shape[:2]); E = np.zeros(im.shape[:2]); M = np.zeros(im.shape[:2]); k = int(1.0 / np.median(np.diff(tf))) | 1
for j in range(im.shape[0]):
    for i in range(im.shape[1]):
        f = im[j, i]; tr = median_filter(f, k, mode='nearest'); c, *_ = np.linalg.lstsq(X[near], (f - tr)[near], rcond=None)
        A[j, i] = math.hypot(*c); M[j, i] = np.median(f[near]); E[j, i] = np.median(tr[prim] - f[prim])
sx, sy = px - (xi - h), py - (yi - h)
pk = np.unravel_index(np.argmax(A), A.shape)
say(f'Pixels, s89 camera 3 CCD 1 (star at cutout x {sx:.2f}, y {sy:.2f}; 21 arcsec/px):')
say(f'  2.5026/d signal peaks at pixel x {pk[1]}, y {pk[0]}: {math.hypot(pk[1]-sx, pk[0]-sy)*21:.0f} arcsec from the star, '
    f'{1e3*A[pk]/M[pk]:.0f} ppt of that pixel\'s flux; in the star\'s 3x3 pixels {1e3*A[6:9,6:9].sum()/M[6:9,6:9].sum():.1f} ppt')
pe = np.unravel_index(np.argmax(E), E.shape)
say(f'  primary eclipse: deepest pixel x {pe[1]}, y {pe[0]} ({math.hypot(pe[1]-sx, pe[0]-sy)*21:.0f} arcsec from the star); 3x3 depth {1e3*E[6:9,6:9].sum()/M[6:9,6:9].sum():.1f} ppt')
open(os.path.join(HERE, 'r2593-neighbour-wave-output.txt'), 'w').write('\n'.join(OUT) + '\n')
