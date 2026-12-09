"""Which ZTF source carries the eclipse? For a row of ztf-unseen-epoch.csv, every ZTF DR23 source within a radius
(default 90") of the target is read at TESS's fixed ephemeris (T0, P_T, D from ztf-unseen-epoch.csv): g and r
season-normalised separately, in-eclipse points within 0.4 D of a predicted primary, baseline 0.75-2.5 D away;
depth = baseline median minus in-eclipse median, error 1.25 x baseline scatter / sqrt(n_in), and the nights with
a point at least 100 ppt low. The source's share of the r flux of all ZTF sources within the radius gives the
depth an eclipse of it would need to make TESS's (TESS depth x summed flux / its flux, an upper bound on the
dilution since TESS's aperture holds less than the whole radius). Positions are from ZTF; the Gaia match is by eye
from the separation and magnitude. Needs numpy, pandas, pyarrow, fsspec, aiohttp, astropy-healpix. Run from the
repository root: python reviews/duet-findings/ztf/ztf_neighbour_epoch.py R1763 [radius]; prints to stdout
(reviews/duet-findings/ztf/ztf-neighbour-epoch-output.txt holds the runs)."""
import importlib.util, sys
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location('ue', 'reviews/duet-findings/ztf/ztf_unseen_epoch.py')
ue = importlib.util.module_from_spec(spec); a = sys.argv; sys.argv = ['x']; spec.loader.exec_module(ue); sys.argv = a
rid = sys.argv[1]; rad = float(sys.argv[2]) if len(sys.argv) > 2 else 90.0
o = pd.read_csv('reviews/duet-findings/ztf/ztf-unseen-epoch.csv').set_index('row_id').loc[rid]
c = pd.read_csv('catalogue/systems-table.csv').set_index('row_id').loc[rid]
rows = ue.zl.lightcurves(c.ra_deg, c.dec_deg, rad)
srcs = []
for r in rows:
    for s in srcs:
        if 3600 * np.hypot((r['ra'] - s['ra']) * np.cos(np.radians(r['dec'])), r['dec'] - s['dec']) < 1.5:
            s['lcs'].append(r); break
    else:
        srcs.append(dict(ra=r['ra'], dec=r['dec'], sep=r['sep'], lcs=[r]))
out = []
for s in srcs:
    T, Y, rm = [], [], []
    for r in s['lcs']:
        if len(r['t']) < 20:
            continue
        if r['filter'] == 'r':
            rm.append((len(r['t']), np.median(r['mag'])))
        f = 10 ** (-0.4 * (r['mag'] - np.median(r['mag']))); g = ue.seasons(r['t'])
        for k in np.unique(g):
            m = g == k
            if m.sum() >= 5:
                T.append(r['t'][m]); Y.append(f[m] / np.median(f[m]) - 1)
    if not T:
        continue
    t, y = np.concatenate(T), np.concatenate(Y)
    n = np.round((t - o.T0) / o.P_T); dt = t - (o.T0 + n * o.P_T)
    inn = np.abs(dt) < 0.4 * o.D_d; base = (np.abs(dt) > 0.75 * o.D_d) & (np.abs(dt) < 2.5 * o.D_d)
    rec = dict(sep=round(s['sep'], 1), ra=round(s['ra'], 5), dec=round(s['dec'], 5),
               rmag=round(max(rm)[1], 2) if rm else np.nan, n_pts=len(t), n_in=int(inn.sum()))
    if inn.sum() >= 2 and base.sum() >= 5:
        b0 = np.median(y[base]); sb = 1.4826 * np.median(np.abs(y[base] - b0))
        d = b0 - np.median(y[inn]); e = 1.25 * sb / np.sqrt(inn.sum())
        low = b0 - y[inn] > 0.1
        rec.update(depth_ppt=round(1e3 * d, 1), err_ppt=round(1e3 * e, 1), snr=round(d / e, 1),
                   nights_100ppt=len(np.unique(np.floor(t[inn][low] + 0.3))))
    out.append(rec)
d = pd.DataFrame(out).sort_values('sep')
fl = 10 ** (-0.4 * d.rmag); d['need_ppt'] = (float(o.tess_table_depth_ppt) * fl.sum() / fl).round(0)
print(f'{rid} (TIC {int(c.tic)}): TESS T0 {o.T0} P {o.P_T:.6f} D {24 * o.D_d:.2f} h, tabled depth {o.tess_table_depth_ppt} ppt; '
      f'{len(d)} ZTF sources within {rad:.0f}"')
print(d.to_string(index=False))
