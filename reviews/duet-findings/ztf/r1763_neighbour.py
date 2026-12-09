"""R1763's eclipses in ZTF: the source 31.7" from the target (ZTF r 13.9, 0.5 mag fainter) carries them.
Reads the ZTF DR23 source nearest RA 40.37078, Dec +54.80021 (ztf_lc.lightcurves within 2"), season-normalised as
in ztf_unseen_epoch.py, and fits its own period by a box of TESS's duration (2.94 h) over 8.7400-8.7460 d; the
range where z stays within 1 of the maximum is the error. Reports the primary depth, the depth at phase 0.5 and at
the best secondary phase, the eclipse time against TESS's T0 (ztf-unseen-epoch.csv), and the target's own depth
at the same ephemeris. Needs numpy, pandas, pyarrow, fsspec, aiohttp, astropy-healpix. Run from the repository
root; prints reviews/duet-findings/ztf/r1763-neighbour-output.txt."""
import importlib.util, sys
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location('ue', 'reviews/duet-findings/ztf/ztf_unseen_epoch.py')
ue = importlib.util.module_from_spec(spec); a = sys.argv; sys.argv = ['x']; spec.loader.exec_module(ue); sys.argv = a
o = pd.read_csv('reviews/duet-findings/ztf/ztf-unseen-epoch.csv').set_index('row_id').loc['R1763']
D = o.D_d
nt, ny = ue.ztf_target(40.37078, 54.80021)
ct = pd.read_csv('catalogue/systems-table.csv').set_index('row_id').loc['R1763']
tt, ty = ue.ztf_target(ct.ra_deg, ct.dec_deg)
Ps = np.arange(8.7400, 8.7460, 0.000005)
z = np.array([ue.box_scan(nt, ny, P, D)[0] for P in Ps])
k = np.nanargmax(z); P = Ps[k]; ok = Ps[z >= z[k] - 1]
zz, c, dep, err = ue.box_scan(nt, ny, P, D)
tc = c * P; n0 = np.round((o.T0 - tc) / P); tz = tc + n0 * P
print(f'neighbour: {len(nt)} ZTF points; P {P:.5f} d (z within 1 of max {z[k]:.1f}: {ok.min():.5f}-{ok.max():.5f}); '
      f'TESS P_T {o.P_T:.5f} +- {o.sigma_P:.5f} d')
print(f'  primary depth {1e3 * dep:.0f} +- {1e3 * err:.0f} ppt (box mean); ZTF eclipse time at TESS epoch BTJD {tz:.4f} '
      f'against TESS T0 {o.T0:.4f} ({24 * (tz - o.T0):+.2f} h)')


def depth(t, y, P, tc, D):
    x = ((t - tc) / P + 0.5) % 1 - 0.5
    i = np.abs(x) * P < 0.4 * D; b = (np.abs(x) * P > 0.75 * D) & (np.abs(x) * P < 2.5 * D)
    b0 = np.median(y[b]); s = 1.4826 * np.median(np.abs(y[b] - b0))
    return 1e3 * (b0 - np.median(y[i])), 1e3 * 1.25 * s / np.sqrt(max(i.sum(), 1)), int(i.sum())


for name, off in (('primary', 0.0), ('phase 0.5', 0.5)):
    d, e, n = depth(nt, ny, P, tc + off * P, D)
    print(f'  {name}: {d:.0f} +- {e:.0f} ppt ({n} points)')
best = max(((depth(nt, ny, P, tc + f * P, D)[0], f) for f in np.arange(0.2, 0.8, 0.002)))
d, e, n = depth(nt, ny, P, tc + best[1] * P, D)
print(f'  deepest secondary box over phases 0.2-0.8: {d:.0f} +- {e:.0f} ppt at phase {best[1]:.3f} ({n} points)')
d, e, n = depth(tt, ty, o.P_T, o.T0, D)
print(f'target (TIC {int(ct.tic)}) at TESS ephemeris: {d:.0f} +- {e:.0f} ppt ({n} points)')
