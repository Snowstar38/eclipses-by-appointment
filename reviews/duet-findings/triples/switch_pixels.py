"""Switch candidates on FFI-cube pixels: is the eclipse on the target when it is on, and gone from every pixel near
it when it is off?

For each sector of a row: a 15 x 15 cutout of the FFI cube (novelty/tess_cube.py) centred on the target
(tess-point), background = median of pixels 5 px or more out. Light curves for the target aperture (r <= 1.6 px)
and for every pixel, 30-min bins, quality 0, a running median of width max(4 T14, 0.75 d) with the predicted
eclipses (switch_search.py's ephemeris) masked. Per sector: the target-aperture depth (central half of T14 against
the 1-2.5 T14 ring, mid-eclipse free within +-T14/2), and the per-pixel depth map at that shift, in units of each
pixel's out-of-eclipse flux (fractional) and of the target aperture's flux (ppt of the target's light), with the
peak pixel and its distance from the star.
Run from the repository root:  python3 reviews/duet-findings/triples/switch_pixels.py ROW_ID [ROW_ID ...]
                           or:  python3 reviews/duet-findings/triples/switch_pixels.py ROW_ID SECTOR [SECTOR ...]
Appends to switch-pixels-output.txt next to this script.
"""
import importlib.util, os, sys
import numpy as np, pandas as pd
from tess_stars2px import tess_stars2px_function_entry as s2p
HERE = os.path.dirname(os.path.abspath(__file__))
def mod(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
TC = mod('tc', os.path.join(HERE, '..', 'novelty', 'tess_cube.py'))
ss = mod('ss', os.path.join(HERE, 'switch_search.py'))


def bin30(t, F):
    b = np.floor((t - t[0]) / (30 / 1440)).astype(int); n = np.bincount(b); k = n > 0
    tb = np.bincount(b, t)[k] / n[k]
    Fb = np.array([np.bincount(b, f)[k] / n[k] for f in F.reshape(-1, len(t))])
    return tb, Fb


def sector(rid, tic, ra, dec, s, P, T0, W, L):
    o = s2p(tic, ra, dec)
    hit = [(cam, ccd, col, row) for ss_, cam, ccd, col, row in zip(o[3], o[4], o[5], o[6], o[7]) if ss_ == s]
    if not hit: return
    cam, ccd, col, row = hit[0]
    try: d = TC.cached_cutout(s, cam, ccd, int(round(row)) - 8, int(round(col)) - 8, 15, f'sw{tic}')
    except Exception as e: L.append(f'  s{s}: no cutout ({e})'); return
    f = d['flux']; t = (d['TSTART'] + d['TSTOP']) / 2; q = d.get('DQUALITY', d.get('QUALITY'))
    yc, xc = 7 + (row - round(row)), 7 + (col - round(col))
    yy, xx = np.mgrid[:15, :15]; r = np.hypot(yy - yc, xx - xc); ap = r <= 1.6; bk = r >= 5
    bkg = np.nanmedian(f[bk], axis=0)
    ok = (q == 0) & np.all(np.isfinite(f), axis=(0, 1)) & np.isfinite(bkg)
    if ok.sum() < 100: L.append(f'  s{s}: too few good cadences'); return
    pix = (f - bkg)[:, :, ok]; t = t[ok]
    tb, Pb = bin30(t, pix.reshape(225, -1)); Pb = Pb.reshape(15, 15, -1)
    A = Pb[ap].sum(0)
    dt0 = (((tb - T0) / P + 0.5) % 1 - 0.5) * P; msk = np.abs(dt0) < 0.75 * W
    def detr(y):
        m = np.median(y[~msk]); return y / ss.runmed(tb, y, max(4 * W, 0.75), msk) - 1 if m > 0 else y - ss.runmed(tb, y, max(4 * W, 0.75), msk)
    ya = detr(A); g = np.isfinite(ya)
    sd = 1.4826 * np.median(np.abs(ya[g & ~msk] - np.median(ya[g & ~msk])))
    best = None
    for sh in np.arange(-0.5, 0.501, 0.125) * W:
        dt = dt0 - sh; inn = g & (np.abs(dt) < 0.25 * W); ring = g & (np.abs(dt) > W) & (np.abs(dt) < 2.5 * W)
        if inn.sum() < 3 or ring.sum() < 10: continue
        dep = np.mean(ya[ring]) - np.mean(ya[inn])
        if best is None or dep > best[0]: best = (dep, sh, inn, ring)
    if best is None: L.append(f'  s{s}: no eclipse window covered'); return
    dep, sh, inn, ring = best
    err = sd * np.sqrt(1 / inn.sum() + 1 / ring.sum())
    # per-pixel depth in flux units relative to the target aperture's flux
    Am = np.median(A)
    D = np.zeros((15, 15))
    for i in range(15):
        for j in range(15):
            y = Pb[i, j]; base = ss.runmed(tb, y, max(4 * W, 0.75), msk); z = y - base
            D[i, j] = (np.nanmean(z[ring]) - np.nanmean(z[inn])) / Am
    k = np.unravel_index(np.nanargmax(D), D.shape)
    dist = np.hypot(k[0] - yc, k[1] - xc)
    near = D[np.hypot(yy - yc, xx - xc) <= 3].sum()
    tot = D[r < 7].sum()
    nev = len(np.unique(np.round((tb[inn] - T0) / P)))
    L.append(f'  s{s} (cam {cam} ccd {ccd}): target aperture {dep*1e3:.1f} ± {err*1e3:.1f} ppt at {sh*24:+.1f} h, {nev} eclipses; '
             f'pixel map: peak {D[k]*1e3:.1f} ppt of the target flux at {dist:.1f} px; within 3 px {near*1e3:.1f}, within 7 px {tot*1e3:.1f} ppt')


def main(rid, secs=None):
    d = pd.read_csv(os.path.join(HERE, 'switch-search-sectors.csv')); g = d[d.row_id == rid]
    r = ss.rows().set_index('row_id').loc[rid]
    tic, P, T0, W = int(r.tic), g.P_fit.iloc[0], g.T0.iloc[0], g.T14_h.iloc[0] / 24
    L = [f'{rid} TIC {tic}: P {P:.6f} d, T0 {T0:.4f}, T14 {W*24:.2f} h (switch_search.py)']
    for s in (secs or sorted(g.sector.unique())): sector(rid, tic, r.ra_deg, r.dec_deg, int(s), P, T0, W, L); print(L[-1], flush=True)
    open(os.path.join(HERE, 'switch-pixels-output.txt'), 'a').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) > 1 and a[1].isdigit(): main(a[0], [int(x) for x in a[1:]])
    else:
        for x in a: main(x)
