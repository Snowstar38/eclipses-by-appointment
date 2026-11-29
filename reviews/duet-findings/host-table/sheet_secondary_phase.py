"""Where the review sheets put the secondary, against Earthshine's secondary phase and the table column.
Run from the repository root:  python3 reviews/duet-findings/host-table/sheet_secondary_phase.py   (needs Pillow)
Writes sheet-secondary-phase.csv next to this script.

Each Nov 23 review sheet's panel 3 is the light curve folded at the adopted P from the adopted epoch, phase -0.25
to 0.75, with a black binned-median line. The axes frame is found from its spines; inside it, the lowest point of
the black line in each pixel column gives the folded curve. The secondary is the deepest dip at least 0.06 in
phase from the primary (phase 0); a dip under 0.04 of the panel height is none, and a fold whose primary
fills under 0.1 of it is swamped by scatter. Rows: Earthshine finds a real secondary more than 0.04 from phase 0.5.
"""
import os
import numpy as np
import pandas as pd
from PIL import Image

SH = 'reviews/2026-11-23-pipeline-and-survey-review/sheets/'
D = 'reviews/duet-findings/host-table/'
h = pd.read_csv('reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv').set_index('review_id')
E = pd.read_csv(D + 'earthshine-pop-results-855.csv').drop_duplicates('review_id').set_index('review_id')
have = {int(f[4:-4]) for f in os.listdir(SH) if f.startswith('TIC-') and f.endswith('.png')}


def fold_curve(tic):
    im = np.asarray(Image.open(f'{SH}TIC-{tic}.png').convert('RGB')).astype(int)
    blk = im.sum(2) < 200
    x0, x1 = 80, 789                                       # panel 3 vertical spines (same on every sheet)
    cover = blk[:, x0 + 1:x1].mean(1)
    spines = [y for y in range(420, 720) if cover[y] > 0.97 and blk[y, x0] and blk[y, x1]]
    y0 = min(spines)
    y1 = min(y for y in spines if y >= y0 + 120)           # the frame's bottom; flat binned lines lie between
    inner = blk[y0 + 2:y1 - 1, x0 + 2:x1 - 1]
    col = np.array([np.where(inner[:, c])[0].max() if inner[:, c].any() else np.nan for c in range(inner.shape[1])])
    col = col / (y1 - y0)                                  # depth in units of the panel height
    ph = -0.25 + (np.arange(inner.shape[1]) + 2) / (x1 - x0) * 1.0
    return ph, col


rows = []
for rid in E.index:
    r = E.loc[rid]
    if not (r.sec_real is True or r.sec_real == 'True') or abs(r.sec_phase - 0.5) <= 0.04 or rid not in h.index:
        continue
    tic = int(h.loc[rid, 'tic'])
    if tic not in have:
        continue
    ph, y = fold_curve(tic)
    ok = ~np.isnan(y)
    base = np.nanmedian(y)
    p = ph % 1
    dist0 = np.minimum(p, 1 - p)
    prim = np.nanmax(np.where(dist0 < 0.03, y, np.nan)) - base
    cand = np.where(ok & (dist0 > 0.06), y, -np.inf)
    k = int(np.argmax(cand))
    sec_ph, sec_dep = p[k], cand[k] - base
    es = r.sec_phase
    col = h.loc[rid, 'secondary_phase']
    near = lambda a, b: min(abs(a - b), 1 - abs(a - b))
    verdict = 'fold swamped' if not prim >= 0.1 else 'no dip on the sheet' if sec_dep < 0.04 else ('agrees' if near(sec_ph, es) < 0.02 else 'mirrored' if near(sec_ph, 1 - es) < 0.02 else 'neither')
    rows.append(dict(review_id=rid, P_d=r.P_d, sheet_sec_phase=round(sec_ph, 3), sheet_sec_depth=round(sec_dep, 3),
                     sheet_prim_depth=round(prim, 3), earthshine_sec_phase=es, table_column=col,
                     earthshine_vs_sheet=verdict,
                     column_vs_sheet=('' if pd.isna(col) or sec_dep < 0.04 or not prim >= 0.1 else 'agrees' if near(sec_ph, col) < 0.02 else
                                      'mirrored' if near(sec_ph, 1 - col) < 0.02 else 'neither')))
o = pd.DataFrame(rows).set_index('review_id')
o.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sheet-secondary-phase.csv'))
pd.set_option('display.width', 200)
print(o.to_string())
print('\nEarthshine against the sheet:', o.earthshine_vs_sheet.value_counts().to_dict())
print('table column against the sheet:', o.column_vs_sheet.value_counts().to_dict())
