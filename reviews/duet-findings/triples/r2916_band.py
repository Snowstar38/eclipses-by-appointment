"""R2916 (TIC 409899510, 3.2766 d): eclipse depth and duration in every TESS sector that holds the star, from 3x3-pixel
photometry of the full-frame cubes on MAST's public bucket (byte-range cutouts; per-frame background from the faintest
third of a 15x15 cutout; quality 0).  Sectors 8 (2019.1), 34 (2021.1), 61 (2023.1), 88 (2025.1), 99 (2025.9), 111 (2026.9).
Per sector all primaries are fitted together with one exposure-averaged trapezoid (free shift, depth, T14, flat part,
linear baseline per event after a median-filter detrend outside eclipse), and likewise all secondaries.
Errors: residual-bootstrap of whole events (200 draws).
python3 r2916_band.py -> r2916-band.csv, r2916-band-output.txt, r2916-cube-lc.npz (points within 1.6 eclipse widths)"""
import os, sys, csv
import numpy as np
from astropy.wcs import WCS
from astropy.time import Time
from scipy.optimize import least_squares
from scipy.ndimage import median_filter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '2026-12-19-dr4-fold-review', 'scripts'))
import wcsmeta as WM
RA, DEC = 126.92624806, -17.16146306
P = 3.276626795; T0 = 3718.520767; PH2 = 0.4997922; D = 2.4 / 24
CUBES = [(8, 2, 4), (34, 2, 3), (61, 2, 3), (88, 2, 3), (99, 1, 1), (111, 2, 2)]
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
    good = (f > 0.5 * np.median(f)) & (bk < 2.5 * np.median(bk) + 1)
    return tf[good], f[good] / np.median(f[good]), float(np.median(f[good])), (px, py)
def exptime(s): return 1800 / 86400 if s <= 26 else (600 / 86400 if s <= 55 else 200 / 86400)
SUB = np.linspace(-0.4, 0.4, 5)
def trap(x, tc, dep, T14, Tf):
    a = np.abs(x - tc); z = np.ones_like(x); z[a <= Tf / 2] = 1 - dep; m = (a > Tf / 2) & (a < T14 / 2)
    z[m] = 1 - dep * (T14 / 2 - a[m]) / max((T14 - Tf) / 2, 1e-5); return z
def model(x, p, ex):
    xs = (x[:, None] + SUB[None, :] * ex).ravel(); return trap(xs, *p).reshape(len(x), len(SUB)).mean(1)
def stackfit(x, y, ev, ex):
    def fit(xx, yy):
        r = least_squares(lambda p: yy - model(xx, p, ex), [0, 0.02, D, D * 0.2],
                          bounds=([-0.03, 0, 0.3 * D, 0], [0.03, 0.5, 2.5 * D, 2 * D])); return r.x
    p = fit(x, y); u = np.unique(ev); rng = np.random.default_rng(1); bs = []
    for _ in range(200):
        pick = rng.choice(u, len(u)); idx = np.concatenate([np.where(ev == k)[0] for k in pick])
        try: bs.append(fit(x[idx], y[idx]))
        except Exception: pass
    bs = np.array(bs); return p, np.std(bs, 0)
def main():
  rows = []; keep_lc = {}
  for s, cam, ccd in CUBES:
      t, f, lev, pxy = cutout(s, cam, ccd)
      ex = exptime(s); yr = Time(t.mean() + 2457000, format='jd').decimalyear
      xP = t - (T0 + np.round((t - T0) / P) * P); xS = t - (T0 + PH2 * P) - np.round((t - T0 - PH2 * P) / P) * P
      oot = (np.abs(xP) > 0.8 * D + 0.03) & (np.abs(xS) > 0.8 * D + 0.03)
      k = max(int(0.6 / np.median(np.diff(t))) | 1, 5)
      fl = f / np.interp(t, t[oot], median_filter(f[oot], k, mode='nearest'))
      near = (np.abs(xP) < 1.6 * D) | (np.abs(xS) < 1.6 * D)
      keep_lc[f's{s}'] = np.vstack([t[near], fl[near]]).astype(np.float64)
      rms = 1e3 * 1.4826 * np.median(np.abs(fl[oot] - 1))
      res = {}
      for kind, x, cyc in (('P', xP, np.round((t - T0) / P)), ('S', xS, np.round((t - T0 - PH2 * P) / P))):
          w = np.abs(x) < 1.6 * D; ev = cyc[w]
          keep = [c for c in np.unique(ev) if np.sum((x[w] > -D / 2) & (x[w] < 0) & (ev == c)) >= 2 and np.sum((x[w] < D / 2) & (x[w] > 0) & (ev == c)) >= 2]
          m = np.isin(ev, keep)
          if len(keep) < 1: res[kind] = None; continue
          p, e = stackfit(x[w][m], fl[w][m], ev[m], ex)
          res[kind] = (len(keep), p, e)
      for kind in 'PS':
          if res[kind] is None: continue
          n, p, e = res[kind]
          rows.append(dict(sector=s, year=round(yr, 3), kind=kind, events=n, depth_ppt=round(p[1] * 1e3, 2), err_depth=round(e[1] * 1e3, 2),
                           T14_h=round(p[2] * 24, 3), err_T14=round(e[2] * 24, 3), flat_h=round(p[3] * 24, 3), shift_min=round(p[0] * 1440, 2),
                           err_shift=round(e[0] * 1440, 2), level=round(lev), rms_ppt=round(rms, 2), px=round(pxy[0], 1), py=round(pxy[1], 1)))
      say(f"s{s} ({yr:.2f}) cam {cam} ccd {ccd}: level {lev:.0f}, rms {rms:.2f} ppt | " + ' | '.join(
          f"{kd} {res[kd][0]} ev {res[kd][1][1]*1e3:.1f}+-{res[kd][2][1]*1e3:.1f} ppt T14 {res[kd][1][2]*24:.2f}+-{res[kd][2][2]*24:.2f} h shift {res[kd][1][0]*1440:+.1f} min"
          for kd in 'PS' if res[kd]))
  with open(os.path.join(HERE, 'r2916-band.csv'), 'w', newline='') as fo:
      W = csv.DictWriter(fo, list(rows[0])); W.writeheader(); W.writerows(rows)
  open(os.path.join(HERE, 'r2916-band-output.txt'), 'w').write('\n'.join(OUT) + '\n')
  np.savez_compressed(os.path.join(HERE, 'r2916-cube-lc.npz'), **keep_lc)


if __name__ == '__main__':
    main()
