"""R1778 (TIC 347724330): which of the 21 periods its three TESS eclipses allow does ZTF's light keep?
The three primary eclipses (host-table/alias-search-output.txt: BTJD 1825.162, 2919.666, 3649.342; 82-88 ppt,
D 0.19 d from ztf-unseen-epoch.csv) allow P = 1824.18/n for the n listed there. For each, every predicted
eclipse in ZTF DR23's span (ztf_unseen_epoch.ztf_target: g and r, season-normalised) is read: ZTF points within
0.4 D of mid-eclipse, their individual drops against the median of points 0.75-2.5 D away, and the number of
nights with a point at least half the expected 59 ppt low. A period is excluded when at least 3 in-eclipse points
on at least 2 nights all sit less than half the expected depth low (a flat eclipse box, the eclipse being flat-
bottomed over its central 0.8 D), and kept when its in-eclipse points dip; with fewer points it is untested. The
times are fixed to TESS's three eclipses (each to about 0.003 d), so the predicted times are good to well under
0.4 D over ZTF's span for every n. Needs numpy, pandas, pyarrow, fsspec, aiohttp, astropy-healpix. Run from the
repository root; prints reviews/duet-findings/ztf/r1778-aliases-ztf-output.txt."""
import importlib.util, sys
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location('ue', 'reviews/duet-findings/ztf/ztf_unseen_epoch.py')
ue = importlib.util.module_from_spec(spec); a = sys.argv; sys.argv = ['x']; spec.loader.exec_module(ue); sys.argv = a

T = np.array([1825.162, 2919.666, 3649.342]); SPAN = T[-1] - T[0]; D = 0.1917; EXP = 58.8 / 0.998
N = [5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100, 105]
c = pd.read_csv('catalogue/systems-table.csv').set_index('row_id').loc['R1778']
zt, zy = ue.ztf_target(c.ra_deg, c.dec_deg)
print(f'R1778: ZTF {len(zt)} points, BTJD {zt.min():.1f}-{zt.max():.1f}; expected depth {EXP:.0f} ppt, D {24 * D:.1f} h')
# check the n list against the three eclipses
for n in N:
    P = SPAN / n
    resid = [(x - T[0]) / P - round((x - T[0]) / P) for x in T]
    k = np.round((zt - T[0]) / P); dt = zt - (T[0] + k * P)
    inn = np.abs(dt) < 0.4 * D; base = (np.abs(dt) > 0.75 * D) & (np.abs(dt) < 2.5 * D)
    drops = []
    for kk in np.unique(k[inn]):
        mi = inn & (k == kk); mb = base & (k == kk)
        b0 = np.median(zy[mb]) if mb.sum() >= 2 else np.median(zy[base])
        drops += list(1e3 * (b0 - zy[mi]))
    drops = np.array(drops); nights = len(np.unique(np.floor(zt[inn] + 0.3)))
    lown = len(np.unique(np.floor(zt[inn][np.isin(np.arange(inn.sum()), np.where(drops > EXP / 2)[0])] + 0.3))) if len(drops) else 0
    if inn.sum() >= 3 and nights >= 2 and np.all(drops < EXP / 2):
        v = 'excluded'
    elif lown >= 1:
        v = 'kept (dips)'
    else:
        v = 'untested'
    ds = ' '.join(f'{d:.0f}' for d in drops)
    print(f'  P {P:9.5f} d (n {n:3d}, TESS residuals {max(abs(np.array(resid))) * P * 24:.2f} h): {inn.sum()} in-eclipse points on {nights} nights,'
          f' drops [{ds}] ppt -> {v}')
