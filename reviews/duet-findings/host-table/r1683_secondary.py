"""R1683 (TIC 321414434): the secondary eclipse the row calls absent.
Run from the repository root:  python3 reviews/duet-findings/host-table/r1683_secondary.py   (needs Pillow)

Reads the row, Earthshine's fit and the review sheet's sector-20 light-curve panel (panel 1), and finds every
dip in that panel by the lowest plotted point in each pixel column.
"""
import numpy as np
import pandas as pd
from PIL import Image

h = pd.read_csv('reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv').set_index('review_id').loc['R1683']
f = pd.read_csv('reviews/duet-findings/host-table/earthshine-pop-results-855.csv').set_index('review_id').loc['R1683']
print(f"row: P {h.adopted_period_days} d, alternative {h.period_alternative_days} d, depth {h.depth_ppt} ppt")
print(f"row text: {h.period_resolution}")
print(f"\nEarthshine fit ({f.sectors}, {f.n_pts} points): primary {f.depth_fit_ppt} ppt, T14 {f.T14_fit_h} h; "
      f"odd/even {f.depth_even_ppt}/{f.depth_odd_ppt} ppt ({f.oddeven_sigma} sigma)")
print(f"  secondary at phase {f.sec_phase}, {f.sec_depth_ppt} +- {f.sec_depth_err_ppt} ppt (SNR {f.sec_snr}), T14 {f.sec_T14_h} h; "
      f"e cos w = {f.ecosw}; reading '{f.reading}', '{f.period_check}'")

im = np.asarray(Image.open('reviews/2026-11-23-pipeline-and-survey-review/sheets/TIC-321414434.png').convert('RGB')).astype(int)
x0, x10 = 95, 373                       # panel 1 axis: day 0 and day 10 tick positions (pixels)
y_top = 150
sub = im[y_top:200, 90:840]             # sector 20 part of panel 1, around flux 1
blue = (sub[:, :, 2] > 150) & (sub[:, :, 2] - sub[:, :, 0] > 40)
low = np.array([np.where(blue[:, c])[0].max() + y_top if blue[:, c].any() else -1 for c in range(sub.shape[1])])
base = np.median(low[low > 0])
dips, cur = [], []
for c, y in enumerate(low):
    if y >= base + 2:
        cur.append((c + 90, y))
    elif cur:
        dips.append(cur)
        cur = []
pred = [1846.95, 1853.24, 1859.53, 1865.83]        # the sheet's predicted primaries in s20 (BTJD)
day0 = pred[0] - (218 - x0) / (x10 - x0) * 10     # first primary sits at pixel 218
P = h.adopted_period_days
print(f"\nsheet panel 1, sector 20 (baseline at pixel row {base:.0f}; a dip is 2 or more pixels lower):")
for d in dips:
    xs = np.array([c for c, _ in d])
    depth_px = max(y for _, y in d) - base
    t = day0 + ((xs.mean()) - x0) / (x10 - x0) * 10
    ph = ((t - h.adopted_epoch_btjd) / P) % 1
    print(f"  BTJD {t:8.2f}  phase {ph:.2f}  depth {depth_px:.0f} px  -> {'primary' if min(ph, 1 - ph) < 0.1 else 'secondary'}")
print("\nThe secondary sits midway between primaries in every covered half-cycle of sector 20 (the fourth falls in the")
print("mid-sector gap). Sector 60's product is scatter, so a fold over both sectors hides it. A dip at phase 0.5 of P")
print("is at phase 0.25 or 0.75 of 2P, where twins at 2P cannot put an eclipse: P is the period, the orbit is circular")
print("(|e cos w| ~ 0.001), and 2P is excluded by the light curve alone.")
