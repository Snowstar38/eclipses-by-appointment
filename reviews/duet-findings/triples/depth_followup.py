"""Generic copy of r2916_band.py for other stars flagged by additions_depth_sweep.py (R3227, R2861, R2857, R2937): eclipse depth and duration in every TESS sector that holds the star, from 3x3-pixel
photometry of the full-frame cubes on MAST's public bucket (byte-range cutouts; per-frame background from the faintest
third of a 15x15 cutout; quality 0), in the sectors where QLP or the reviews list data, cubes found with ffi-pixels/ffi_wcs.py.
Per sector all primaries are fitted together with one exposure-averaged trapezoid (free shift, depth, T14, flat part,
linear baseline per event after a median-filter detrend outside eclipse), and likewise all secondaries.
Errors: residual-bootstrap of whole events (200 draws).
python3 depth_followup.py -> depth-followup.csv, depth-followup-output.txt"""
import os, sys, csv
import numpy as np
from astropy.wcs import WCS
from astropy.time import Time
from scipy.optimize import least_squares
from scipy.ndimage import median_filter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '2026-12-19-dr4-fold-review', 'scripts'))
import wcsmeta as WM
STARS = {  # review_id: tic, ra, dec, P, T0, secondary phase (None = none tabled), T14 (h)
    'R3227': (24083469, 314.06142292254, -6.76426339908084, 8.177778833793159, 3689.628683428944, 0.36905617450995104, 2.35),
    'R2861': (425937489, 5.335558564392788, -62.99718253322147, 15.587768760, 2869.6565115, None, 5.41),
    'R2857': (419538976, 290.52968670212704, -54.602062934584346, 8.120288552, 3190.8505878, None, 4.42),
    'R2937': (26018761, 52.5575039353677, 20.9852174099104, 14.945914402091564, 2688.0521868785972, None, 4.68)}
RA = DEC = P = T0 = PH2 = D = None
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

SECTORS = {'R3227': (55, 81, 92), 'R2861': (1, 2, 29, 95, 102, 103), 'R2857': (13, 27, 67, 94, 104), 'R2937': (42, 43, 44, 70, 71)}


def run(rid):
    global RA, DEC, P, T0, PH2, D
    sys.path.insert(0, os.path.join(HERE, '..', 'ffi-pixels')); import ffi_wcs as FW
    tic, RA, DEC, P, T0, PH2, dh = STARS[rid]; D = dh / 24; rows = []
    for s in SECTORS[rid]:
        for cam, ccd, *_ in FW.locate(s, RA, DEC)[:1]:
            try: t, f, lev, pxy = cutout(s, cam, ccd)
            except Exception as e: say(f'{rid} s{s}: cutout failed {e!r}'[:120]); continue
            ex = exptime(s); yr = Time(t.mean() + 2457000, format='jd').decimalyear
            xP = t - (T0 + np.round((t - T0) / P) * P)
            xS = t - (T0 + PH2 * P) - np.round((t - T0 - PH2 * P) / P) * P if PH2 is not None else np.full_like(t, 9.0)
            oot = (np.abs(xP) > 0.8 * D + 0.03) & (np.abs(xS) > 0.8 * D + 0.03)
            k = max(int(3 * D / np.median(np.diff(t))) | 1, 5)
            fl = f / np.interp(t, t[oot], median_filter(f[oot], k, mode='nearest'))
            rms = 1e3 * 1.4826 * np.median(np.abs(fl[oot] - 1)); txt = []
            for kind, x, cyc in (('P', xP, np.round((t - T0) / P)), ('S', xS, np.round((t - T0 - (PH2 or 0) * P) / P))):
                if kind == 'S' and PH2 is None: continue
                w = np.abs(x) < 1.6 * D; ev = cyc[w]
                keep = [c for c in np.unique(ev) if np.sum((x[w] > -D / 2) & (x[w] < 0) & (ev == c)) >= 2 and np.sum((x[w] < D / 2) & (x[w] > 0) & (ev == c)) >= 2]
                if not keep: continue
                m = np.isin(ev, keep); p, e = stackfit(x[w][m], fl[w][m], ev[m], ex)
                rows.append(dict(review_id=rid, tic=tic, sector=s, cam=cam, year=round(yr, 3), kind=kind, events=len(keep), depth_ppt=round(p[1] * 1e3, 2),
                                 err_depth=round(e[1] * 1e3, 2), T14_h=round(p[2] * 24, 3), err_T14=round(e[2] * 24, 3), shift_min=round(p[0] * 1440, 2),
                                 err_shift=round(e[0] * 1440, 2), level=round(lev), rms_ppt=round(rms, 2)))
                txt.append(f"{kind} {len(keep)} ev {p[1]*1e3:.1f}+-{e[1]*1e3:.1f} ppt T14 {p[2]*24:.2f}+-{e[2]*24:.2f} h shift {p[0]*1440:+.1f}+-{e[0]*1440:.1f} min")
            say(f'{rid} TIC {tic} s{s} ({yr:.2f}) cam {cam}: level {lev:.0f}, rms {rms:.2f} ppt | ' + ' | '.join(txt))
    return rows


if __name__ == '__main__':
    rows = []
    for rid in STARS: rows += run(rid)
    with open(os.path.join(HERE, 'depth-followup.csv'), 'w', newline='') as fo:
        W = csv.DictWriter(fo, list(rows[0])); W.writeheader(); W.writerows(rows)
    open(os.path.join(HERE, 'depth-followup-output.txt'), 'w').write('\n'.join(OUT) + '\n')
