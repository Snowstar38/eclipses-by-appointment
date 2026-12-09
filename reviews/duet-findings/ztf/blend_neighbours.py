"""The two ZTF neighbours that carry a catalogue eclipse (ztf-neighbour-sweep-output.txt): R1745's source 17.6"
away and R1763's 31.7" away. For each, the ZTF DR23 source nearest the given position (ztf_unseen_epoch.ztf_target:
within 2", g and r season-normalised) is searched with a box of the TESS duration over +-1e-3 of the catalogue
period; the range where z stays within 1 of its maximum is the period's error. Reported: the primary depth (median
of points within 0.4 D against the baseline 0.75-2.5 D away), the depth half a period later and the deepest box
over phases 0.2-0.8, the eclipse time at the catalogue epoch against the catalogue's (ffi_ephemeris_test
ephemerides), and the target's own depth on the same ephemeris. Equal primary and secondary in ZTF on top of equal
TESS dips put the neighbour at 2P with twins only if the depths alternate; with ZTF's fold at P the two eclipses are
summed. Needs numpy, pandas, pyarrow, fsspec, aiohttp, astropy-healpix. Run from the repository root; prints
reviews/duet-findings/ztf/blend-neighbours-output.txt."""
import importlib.util, sys
import numpy as np, pandas as pd


def mod(n, p):
    a = sys.argv; sys.argv = ['x']
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    sys.argv = a; return m


ue = mod('ue', 'reviews/duet-findings/ztf/ztf_unseen_epoch.py')
fe = mod('fe', 'reviews/duet-findings/ffi-pixels/ffi_ephemeris_test.py')
E = fe.ephemerides()
cat = pd.read_csv('catalogue/systems-table.csv').set_index('row_id')
NB = {'R1745': (73.49519, 37.76983), 'R1763': (40.37078, 54.80021)}


def depth(t, y, P, tc, D):
    x = ((t - tc) / P + 0.5) % 1 - 0.5
    i = np.abs(x) * P < 0.4 * D; b = (np.abs(x) * P > 0.75 * D) & (np.abs(x) * P < 2.5 * D)
    b0 = np.median(y[b]); s = 1.4826 * np.median(np.abs(y[b] - b0))
    return 1e3 * (b0 - np.median(y[i])), 1e3 * 1.25 * s / np.sqrt(max(i.sum(), 1)), int(i.sum())


for rid, (ra, dec) in NB.items():
    e, c = E.loc[rid], cat.loc[rid]
    P0, t0 = float(e.P), float(e.t0)
    dh = pd.to_numeric(c.primary_duration_h, errors="coerce")
    D = dh / 24 if np.isfinite(dh) else 0.1 * P0 ** (1 / 3)
    nt, ny = ue.ztf_target(ra, dec); tt, ty = ue.ztf_target(c.ra_deg, c.dec_deg)
    st = 0.01 * D * P0 / np.ptp(nt)
    Ps = np.arange(P0 * (1 - 1e-3), P0 * (1 + 1e-3), st)
    z = np.array([ue.box_scan(nt, ny, P, D)[0] for P in Ps])
    k = np.nanargmax(z); P = Ps[k]; ok = Ps[z >= z[k] - 1]
    zz, cc, dep, err = ue.box_scan(nt, ny, P, D)
    tc = cc * P; tz = tc + np.round((t0 - tc) / P) * P
    print(f'{rid} (TIC {int(c.tic)}; catalogue P {P0:.6f} d, epoch BTJD {t0:.4f}, TESS depths {c.primary_depth_ppt} / '
          f'{c.secondary_depth_ppt} ppt, D {24 * D:.2f} h): neighbour at RA {ra}, Dec {dec:+}, {len(nt)} ZTF points')
    print(f'  ZTF period {P:.6f} d (z {z[k]:.1f}; within 1: {ok.min():.6f}-{ok.max():.6f}); eclipse at the catalogue '
          f'epoch BTJD {tz:.4f} ({24 * (tz - t0):+.2f} h)')
    for name, off in (('primary', 0.0), ('phase 0.5', 0.5)):
        d, er, n = depth(nt, ny, P, tc + off * P, D)
        print(f'  {name}: {d:.0f} +- {er:.0f} ppt ({n} points)')
    best = max((depth(nt, ny, P, tc + f * P, D)[0], f) for f in np.arange(0.2, 0.8, 0.002))
    d, er, n = depth(nt, ny, P, tc + best[1] * P, D)
    print(f'  deepest box over phases 0.2-0.8: {d:.0f} +- {er:.0f} ppt at phase {best[1]:.3f} ({n} points)')
    for name, off in (('even', 0.0), ('odd', 1.0)):
        d, er, n = depth(nt, ny, 2 * P, tc + off * P, D)
        print(f'  at 2P, {name} cycles: {d:.0f} +- {er:.0f} ppt ({n} points)')
    d, er, n = depth(tt, ty, P0, t0, D)
    print(f'  target (TIC {int(c.tic)}) at the catalogue ephemeris: {d:.0f} +- {er:.0f} ppt ({n} points)')
