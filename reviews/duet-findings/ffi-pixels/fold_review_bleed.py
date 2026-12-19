"""Saturated stars in the December 19 fold review's difference images (reviews/2026-12-19-dr4-fold-review).

For a saturated star the review's Gaussian centroid of the missing light lands 1-2.5 px along the CCD
column: charge spreads along the column, the trail shortens during an eclipse, and the missing light
shows at the trail's ends. Three tests on the stored 11 x 11 images (diff.json), per sector, for every
star whose own image (within 1.5 px of its expected position) has two or more pixels within 20% of a
maximum above 60,000 e/s:
  1. depth over the whole cutout (charge is conserved along the column), and in the star's
     unsaturated near-wing pixels: the columns either side of the saturated ones, rows within one of
     the saturated core. Those pixels hold the star's own wings and do not bleed. A neighbour's missing
     light is modelled as the star's own wing-column row profile shifted by the fitted row offset; the
     ratio near-wing depth / total depth it predicts is given beside the measured one.
  2. the fitted offset turned into a sky vector with each cube's CD matrix (ffi_wcs.cube_meta), with
     the position angle of the detector column: a neighbour keeps one sky position across sectors,
     bleed follows the column.
Writes ffi-pixels/fold-review-bleed.csv. Also prints the sky vectors of R788 (TIC 1269035, unsaturated)
as a control. Needs network access to the public TESS cubes for the WCS (cached in ~/.cache/eba-tess).
Run from the repository root: python3 reviews/duet-findings/ffi-pixels/fold_review_bleed.py"""
import json, glob, os, sys, math, csv
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ffi_wcs as FW
REV = os.path.join(HERE, '..', '..', '2026-12-19-dr4-fold-review')


def near_mask(sat, shape):
    rr, cc = np.where(sat); c0, c1, r0, r1 = cc.min(), cc.max(), rr.min(), rr.max()
    m = np.zeros(shape, bool)
    for c in (c0 - 1, c1 + 1):
        if 0 <= c < shape[1]:
            for r in range(shape[0]):
                dist = 0 if r0 <= r <= r1 else min(abs(r - r0), abs(r - r1))
                m[r, c] = dist <= 1
    return m


def neighbour_ratio(D, sat, shift_rows):
    rr, cc = np.where(sat); c0, c1, r0, r1 = cc.min(), cc.max(), rr.min(), rr.max()
    out = []
    for c in (c0 - 1, c1 + 1):
        if not 0 <= c < D.shape[1]: continue
        P = np.clip(D[:, c], 0, None); r = np.arange(len(P))
        Q = np.interp(r - shift_rows, r, P, left=0, right=0)
        nm = np.array([(0 if r0 <= i <= r1 else min(abs(i - r0), abs(i - r1))) <= 1 for i in r])
        out.append((Q[nm].sum() / P[nm].sum()) / (Q.sum() / P.sum()))
    return float(np.mean(out))


def sky(s):
    w = FW.cube_meta(s['sector'], s['cam'], s['ccd'])['wcs']
    CD = np.array([[w['CD1_1'], w['CD1_2']], [w['CD2_1'], w['CD2_2']]]) * 3600
    dx = s['diff_fit'][0] - s['direct_fit'][0]; dy = s['diff_fit'][1] - s['direct_fit'][1]
    e, n = CD @ np.array([dx, dy]); ce, cn = CD @ np.array([0, 1.0])
    return dx, dy, e, n, math.degrees(math.atan2(e, n)) % 360, math.degrees(math.atan2(ce, cn)) % 180


rows = []
for f in sorted(glob.glob(REV + '/stars/*/diff.json')):
    tic = f.split('/')[-2]; d = json.load(open(f))
    for s in d.get('sectors', []):
        if s.get('direct') is None or s.get('diff') is None: continue
        D = np.array(s['direct'], float); M = np.array(s['diff'], float)
        mx = D.max(); sat = D > 0.8 * mx; rr, cc = np.where(sat)
        ex, ey = s['expected_xy']
        if not (mx > 6e4 and len(rr) >= 2 and np.min(np.hypot(cc - ex, rr - ey)) < 1.5): continue
        near = near_mask(sat, D.shape)
        faint = D < 0.005 * mx
        sig = 1.4826 * np.median(np.abs(M[faint] - np.median(M[faint])))
        var = sig ** 2 * (1 + np.clip(D, 0, None) / max(np.median(np.abs(D[faint])), 50))
        tot = 1e3 * M.sum() / D.sum(); nw = 1e3 * M[near].sum() / D[near].sum()
        enw = 1e3 * np.sqrt(var[near].sum()) / D[near].sum()
        dx, dy, e, n, pa, cpa = sky(s)
        rows.append(dict(tic=tic, sector=s['sector'], cam=s['cam'], ccd=s['ccd'], direct_max_e_s=round(mx),
                         gauss_offset_arcsec=round(s['offset_arcsec'], 1), gauss_width_px=round(s['diff_fit'][3], 2),
                         dcol_px=round(dx, 2), drow_px=round(dy, 2), offset_east_arcsec=round(e, 1),
                         offset_north_arcsec=round(n, 1), offset_pa_deg=round(pa), column_pa_deg=round(cpa),
                         cutout_depth_ppt=round(tot, 2), near_wing_depth_ppt=round(nw, 2), near_wing_err_ppt=round(enw, 2),
                         near_wing_light_frac=round(D[near].sum() / D.sum(), 3),
                         near_over_total=round(nw / tot, 2), neighbour_model_near_over_total=round(neighbour_ratio(D, sat, dy), 2)))
out = os.path.join(HERE, 'fold-review-bleed.csv')
with open(out, 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows: print(r)
print('\ncontrol, R788 (TIC 1269035, unsaturated): sector, offset east, north (arcsec), PA, column PA')
for s in json.load(open(REV + '/stars/1269035/diff.json'))['sectors']:
    dx, dy, e, n, pa, cpa = sky(s); print(s['sector'], round(e, 1), round(n, 1), round(pa), round(cpa))
