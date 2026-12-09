"""ZTF periods for two probable systems whose TESS period is weak or wrong (ztf-unseen-epoch.csv).
R1026 (TIC 155675618, one TESS sector, 92): z of a box of TESS's duration on the target's ZTF light against trial
period over the +-3 sigma_P window, with the range where z stays within 1 of its maximum, and TESS's z at the
catalogue, TESS-refit and ZTF periods. R1778 (TIC 347724330): a blind ZTF box search over 10-120 d (D 0.1917 d),
the top peaks, and those that put all three TESS eclipses (host-table/alias-search-output.txt) within 2 h of the
box. Needs numpy, pandas, pyarrow, fsspec, aiohttp, astropy, astropy-healpix. Run from the repository root; prints
reviews/duet-findings/ztf/ztf-unseen-periods-output.txt."""
import importlib.util, sys
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location('ue', 'reviews/duet-findings/ztf/ztf_unseen_epoch.py')
ue = importlib.util.module_from_spec(spec); a = sys.argv; sys.argv = ['x']; spec.loader.exec_module(ue); sys.argv = a
o = pd.read_csv('reviews/duet-findings/ztf/ztf-unseen-epoch.csv').set_index('row_id')
cat = pd.read_csv('catalogue/systems-table.csv').set_index('row_id')

r, c = o.loc['R1026'], cat.loc['R1026']
zt, zy = ue.ztf_target(c.ra_deg, c.dec_deg); D = r.D_d
w = 3 * r.sigma_P; st = 0.01 * D * r.P_T / np.ptp(zt)
Ps = np.arange(r.P_T - w, r.P_T + w, st)
z = np.array([ue.box_scan(zt, zy, P, D)[0] for P in Ps]); k = np.nanargmax(z); Pz = Ps[k]; ok = Ps[z >= z[k] - 1]
zz, cc, dep, err = ue.box_scan(zt, zy, Pz, D)
x = ((zt / Pz - cc + 0.5) % 1) - 0.5; inn = np.abs(x) * Pz < 0.5 * D
t, y, used = ue.ch.lightcurve(int(c.tic))
tz = [ue.box_scan(t, y, P, D)[0] for P in (c.eclipse_period_d, r.P_T, Pz)]
print(f'R1026 (TIC {int(c.tic)}): ZTF {len(zt)} points over {np.ptp(zt):.0f} d; best P {Pz:.6f} d (z {z[k]:.1f}; within 1: '
      f'{ok.min():.6f}-{ok.max():.6f}), box depth {1e3 * dep:.0f} ppt from {inn.sum()} points on '
      f'{len(np.unique(np.floor(zt[inn] + 0.3)))} nights; catalogue {c.eclipse_period_d:.6f} d, TESS refit {r.P_T:.6f} +- '
      f'{r.sigma_P:.6f} d; TESS sector(s) {used}: z {tz[0]:.1f} at the catalogue period, {tz[1]:.1f} at the refit, '
      f'{tz[2]:.1f} at ZTF\'s')

c = cat.loc['R1778']
zt, zy = ue.ztf_target(c.ra_deg, c.dec_deg)
T = np.array([1825.162, 2919.666, 3649.342]); D = 0.1917
P = 10.0; res = []
while P < 120:
    z, cc, dep, err = ue.box_scan(zt, zy, P, D)
    rr = ((((T / P) % 1) - cc + 0.5) % 1 - 0.5) * P * 24
    res.append((z, P, 1e3 * dep, np.abs(rr).max()))
    P += 0.05 * D * P * P / np.ptp(zt)
res = np.array(res)
print(f'R1778 (TIC {int(c.tic)}): ZTF {len(zt)} points; blind box search 10-120 d, top peaks:')
seen = []
for i in np.argsort(-res[:, 0]):
    if any(abs(res[i, 1] / s - 1) < 0.002 for s in seen):
        continue
    seen.append(res[i, 1])
    print(f'  P {res[i, 1]:.5f} d  z {res[i, 0]:.1f}  depth {res[i, 2]:.0f} ppt  TESS eclipses up to {res[i, 3]:.1f} h off')
    if len(seen) == 8:
        break
