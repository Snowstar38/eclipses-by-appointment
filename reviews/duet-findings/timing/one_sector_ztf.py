"""ZTF DR23 as an outside test of the single-sector rows whose tabled period disagrees with their own TESS sector
(timing/one-sector-periods.csv, |z| > 3). For each, the target's ZTF light curves (within 2", ztf/ztf_lc.py; each
filter's magnitudes turned into flux about its median) are folded on the tabled period and on the in-sector period,
both from the in-sector epoch, and the mean flux inside half the eclipse duration of the predicted primary is compared
with the rest: depth in ppt and its significance. The right period keeps ZTF's points of 2018-2025 in eclipse.
Run from the repository root:  python3 reviews/duet-findings/timing/one_sector_ztf.py
Prints to timing/one-sector-ztf-output.txt. Needs numpy, pandas, pyarrow, fsspec, aiohttp, astropy-healpix."""
import os, sys, io
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/ztf')
import ztf_lc as zl
HERE = 'reviews/duet-findings/timing/'
a = pd.read_csv(HERE + 'one-sector-periods.csv'); a = a[a.z_tab.abs() > 3]
c = pd.read_csv('catalogue/systems-table.csv').set_index('row_id')
out = io.StringIO()
def pr(*x):
    print(*x); print(*x, file=out)
pr("row: ZTF points on target; depth (ppt) and significance at the tabled period | at the in-sector period; points in eclipse")
for r in a.itertuples():
    ra, de = c.loc[r.review_id, ['ra_deg', 'dec_deg']]
    if de < -30: continue
    L = [l for l in zl.lightcurves(ra, de, 3.0) if l['sep'] < 2 and len(l['t']) >= 30]
    if not L:
        pr(f"{r.review_id}: no ZTF light curve on the target"); continue
    t = np.concatenate([l['t'] for l in L]); fl = np.concatenate([10 ** (-0.4 * (l['mag'] - np.median(l['mag']))) for l in L])
    res = []
    for P in (r.P_tab, r.P):
        ph = ((t - r.T0) / P + 0.5) % 1 - 0.5; w = r.dur_h / 24 / P / 2
        m = np.abs(ph) < w; o = (np.abs(ph) > 2 * w) & (np.abs(np.abs(ph) - 0.5) > 2 * w)
        if m.sum() < 2:
            res.append((np.nan, np.nan, m.sum())); continue
        sd = 1.4826 * np.median(np.abs(fl[o] - np.median(fl[o])))
        dep = (np.median(fl[o]) - fl[m].mean()) * 1e3; res.append((dep, dep / (sd * 1e3 / np.sqrt(m.sum())), m.sum()))
    pr(f"{r.review_id}: {len(t)} pts ({''.join(sorted({l['filter'] for l in L}))}), {np.ptp(t):.0f} d; tabled {res[0][0]:.0f} ppt "
       f"({res[0][1]:.1f} sigma, {res[0][2]} pts) | in-sector {res[1][0]:.0f} ppt ({res[1][1]:.1f} sigma, {res[1][2]} pts); "
       f"TESS depth {c.loc[r.review_id, 'primary_depth_ppt']}")
open(HERE + 'one-sector-ztf-output.txt', 'w').write(out.getvalue())

# Period from ZTF, anchored on the TESS epoch: the significance of the primary-window depth over a grid spanning the
# tabled and in-sector periods +- 5 in-sector sigma; the range where it stays within 1 of its peak is the uncertainty.
pr("\nZTF periods anchored on the in-sector TESS epoch (grid over the tabled and in-sector periods +- 5 sigma):")
REF = []
for r in a.itertuples():
    ra, de = c.loc[r.review_id, ['ra_deg', 'dec_deg']]
    if de < -30: continue
    L = [l for l in zl.lightcurves(ra, de, 3.0) if l['sep'] < 2 and len(l['t']) >= 300]
    if not L: continue
    t = np.concatenate([l['t'] for l in L]); fl = np.concatenate([10 ** (-0.4 * (l['mag'] - np.median(l['mag']))) for l in L])
    lo, hi = min(r.P_tab, r.P - 5 * r.eP), max(r.P_tab, r.P + 5 * r.eP)
    span = max(abs(t - r.T0).max(), 1); step = r.dur_h / 24 / 2 / 20 * r.P / span
    Ps = np.arange(lo, hi + step, step); z = []
    for P in Ps:
        ph = ((t - r.T0) / P + 0.5) % 1 - 0.5; w = r.dur_h / 24 / P / 2
        m = np.abs(ph) < w; o = np.abs(ph) > 2 * w
        if m.sum() < 5: z.append(np.nan); continue
        sd = 1.4826 * np.median(np.abs(fl[o] - np.median(fl[o])))
        z.append((np.median(fl[o]) - fl[m].mean()) / (sd / np.sqrt(m.sum())))
    z = np.array(z); k = np.nanargmax(z); ok = Ps[np.nan_to_num(z, nan=-1e9) >= z[k] - 1]
    Pz, eZ = Ps[k], (ok.max() - ok.min()) / 2 + step
    REF.append(dict(review_id=r.review_id, P_ztf=Pz, eP_ztf=eZ, P_sector=r.P, eP_sector=r.eP, P_tab=r.P_tab))
    pr(f"{r.review_id}: ZTF {Pz:.6f} +- {eZ:.6f} d (peak {z[k]:.1f} sigma); in-sector {r.P:.6f} +- {r.eP:.6f} "
       f"({(Pz - r.P) / np.hypot(eZ, r.eP):+.1f} sigma); tabled {r.P_tab} ({(r.P_tab - Pz) / eZ:+.0f} ZTF sigma)")
pd.DataFrame(REF).round(7).to_csv(HERE + 'one-sector-ztf-periods.csv', index=False)
open(HERE + 'one-sector-ztf-output.txt', 'w').write(out.getvalue())
