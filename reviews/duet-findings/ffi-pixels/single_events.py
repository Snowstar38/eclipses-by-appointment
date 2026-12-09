"""The full-frame-image pixel test for the period-free probable rows whose review gives one eclipse epoch.

period-free-review.csv gives a primary epoch but no period for R728 (3833.891), R761 (2042.2) and R762 (2046.070).
The FFI cube of the sector holding that epoch is put through neighbour_census.one() unchanged, with a period long
enough that only the one eclipse falls in the sector, for boxes of 0.25 to 3 d (no duration is tabled). Where a
cube's WCS (ffi_wcs.py) does not solve, the position is tess-point's, which elsewhere for these stars sits
-0.2 to 0.3 px in column and -0.8 to -1.2 px in row from the WCS position.

Run from the repository root:  python3 reviews/duet-findings/ffi-pixels/single_events.py
Needs numpy, pandas, tess-point (network). Writes single-events.csv and single-events-output.txt here."""
import os, sys, warnings
import numpy as np, pandas as pd
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, HERE)
import neighbour_census as NC, ffi_wcs as W
from tess_stars2px import tess_stars2px_function_entry as s2p
NC.WORK = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'nb-single'); os.makedirs(NC.WORK, exist_ok=True)
cat = pd.read_csv(os.path.join(ROOT, 'catalogue', 'systems-table.csv')).set_index('row_id')
pf = pd.read_csv(os.path.join(ROOT, 'period-free-review.csv'))
OUT, rows = [], []
for rid in ['R728', 'R761', 'R762']:
    c = cat.loc[rid]; t0 = float(pf[pf.existing_review_id == rid].primary_epoch_btjd.iloc[0])
    o = s2p(int(c.tic), c.ra_deg, c.dec_deg)
    for s, cam, ccd in sorted(set((int(a), int(b), int(cc)) for a, b, cc in zip(o[3], o[4], o[5]) if a <= 110)):
        try:
            a, b = W.span(s, cam, ccd)
        except Exception:
            continue
        if not (a + 0.3 < t0 < b - 0.3): continue
        m = W.cube_meta(s, cam, ccd); col, row = W.sky2pix(m['wcs'], c.ra_deg, c.dec_deg); src = 'wcs'
        if not np.isfinite(col):   # the cube's WCS does not solve here: tess-point's pixel, less the -0.1, -1.0 px offset
            k = [j for j in range(len(o[3])) if int(o[3][j]) == s][0]; col, row, src = o[6][k] - 0.1, o[7][k] - 1.0, 'tess-point'
        for D in (0.25, 0.5, 1.0, 1.5, 2.0, 3.0):
            x = pd.Series(dict(sample='single', review_id=f'{rid}-D{D}', tier='probable', sector=s, cam=cam, ccd=ccd,
                               col=float(col), row=float(row), n_pred=1))
            z = pd.Series(dict(P=1e5, t0=t0, primary_duration_h=24 * D, primary_depth_ppt=np.nan, tess_mag=c.tess_mag))
            NC.one((x, z))
            r = pd.read_csv(f'{NC.WORK}/{rid}-D{D}-{s}.csv').iloc[0].to_dict(); r.update(review_id=rid, t0=t0, D_d=D, pix=src)
            rows.append(r)
df = pd.DataFrame(rows)
df.to_csv(os.path.join(HERE, 'single-events.csv'), index=False, float_format='%.4f')
cols = [k for k in ['review_id', 'sector', 'pix', 't0', 'D_d', 'n_ecl', 'tgt_ppt', 'tgt_err', 'peak_dist', 'peak_ppt', 'peak_err', 'peak_over_tgt', 'error'] if k in df]
txt = df[cols].to_string(index=False, float_format=lambda v: f'{v:.2f}')
print(txt); open(os.path.join(HERE, 'single-events-output.txt'), 'w').write(txt + '\n')

# R761's review lists long flat-bottomed events in S27 (2042.16), S39 (2386.3) and S65 (3075.2), 0/8/24 cycles of
# about 43.04 d, which is Gaia DR3's SB1 period (43.0472 d). Every cube sector with a predicted event on that clock:
c = cat.loc['R761']; o = s2p(int(c.tic), c.ra_deg, c.dec_deg); P, t0 = (3075.2 - 2042.16) / 24, 2042.16
rows2 = []
for s, cam, ccd, cp, rp in sorted(set(zip(*[list(map(float, v)) for v in o[3:8]]))):
    s, cam, ccd = int(s), int(cam), int(ccd)
    if s > 110: continue
    try:
        a, b = W.span(s, cam, ccd); m = W.cube_meta(s, cam, ccd); col, row = W.sky2pix(m['wcs'], c.ra_deg, c.dec_deg); src = 'wcs'
    except Exception:
        continue
    if not np.isfinite(col): col, row, src = cp - 0.1, rp - 1.0, 'tess-point'
    n = np.ceil((a + 1 - t0) / P)
    if t0 + n * P > b - 1: continue
    for D in (1.0, 1.5, 2.0, 3.0):
        x = pd.Series(dict(sample='clock', review_id=f'R761c-D{D}', tier='probable', sector=s, cam=cam, ccd=ccd, col=float(col), row=float(row), n_pred=1))
        z = pd.Series(dict(P=P, t0=t0, primary_duration_h=24 * D, primary_depth_ppt=np.nan, tess_mag=c.tess_mag))
        NC.one((x, z))
        r = pd.read_csv(f'{NC.WORK}/R761c-D{D}-{s}.csv').iloc[0].to_dict(); r.update(review_id='R761', pix=src, t_pred=t0 + n * P, D_d=D); rows2.append(r)
d2 = pd.DataFrame(rows2); d2.to_csv(os.path.join(HERE, 'single-events-r761.csv'), index=False, float_format='%.4f')
cols = [k for k in ['review_id', 'sector', 'pix', 't_pred', 'D_d', 'n_ecl', 'tgt_ppt', 'tgt_err', 'peak_dist', 'peak_ppt', 'peak_err', 'peak_over_tgt', 'error'] if k in d2]
txt2 = f'\nR761 on P = {P:.4f} d, t0 = {t0}:\n' + d2[cols].to_string(index=False, float_format=lambda v: f'{v:.2f}')
print(txt2); open(os.path.join(HERE, 'single-events-output.txt'), 'a').write(txt2 + '\n')
