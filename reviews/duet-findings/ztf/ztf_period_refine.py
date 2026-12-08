"""ZTF periods for the systems the +-1e-3 P search recovers (ztf-eclipse-check-wide.csv): z of the best box as a
function of trial period near ZTF's peak, with the range over which z stays within 1 of its maximum as the period's
uncertainty, and the TESS light curve's z at the catalogue and the ZTF periods (single-sector catalogue periods are
uncertain at the 1e-3 level). Run from the repository root; prints to reviews/duet-findings/ztf/ztf-period-refine-output.txt."""
import importlib.util, numpy as np, pandas as pd
def mod(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
ze = mod('ze', 'reviews/duet-findings/ztf/ztf_eclipse_check.py'); zl = ze.zl
ch = mod('ch', 'reviews/duet-findings/novelty/dr4_eb_period_check.py'); tgf = ch.tgf
w = pd.read_csv('reviews/duet-findings/ztf/ztf-eclipse-check-wide.csv')
w = w[w.verdict.str.startswith('eclipse on target')]
cat = pd.read_csv('catalogue/systems-table.csv').set_index('row_id')
for r in w.itertuples():
    c = cat.loc[r.row_id]
    src = [s for s in ze.group(zl.lightcurves(c.ra_deg, c.dec_deg, 30.0)) if s['sep'] < 2][0]
    P0, f = r.P_best, r.box_d / r.P_best
    span = np.ptp(src['t']); step = 0.01 * f * P0 * P0 / span
    Ps = P0 + step * np.arange(-400, 401)
    z = np.array([ze.scan(src['t'], src['y'], P, [f])[0] for P in Ps])
    k = np.isfinite(z); zm = np.nanmax(z); ok = Ps[k][z[k] >= zm - 1]
    Pz = Ps[np.nanargmax(z)]
    t, y, used = ch.lightcurve(int(c.tic))
    line = (f'{r.row_id} (TIC {int(c.tic)}, {r.tier}): ZTF {len(src["t"])} points over {span:.0f} d, P {Pz:.6f} d '
            f'(z within 1 of max {zm:.1f}: {ok.min():.6f}-{ok.max():.6f}); catalogue {c.eclipse_period_d:.6f} d, '
            f'{(Pz / c.eclipse_period_d - 1) * 1e6:+.0f} ppm')
    if t is not None:
        zz = []
        for P in (c.eclipse_period_d, Pz):
            tgf.DUR = [0.1, 0.2, 0.35, 0.6] if P > 4 else [g * P for g in (0.03, 0.06, 0.1, 0.15)]
            zz.append(tgf.scan(t, y, P)[0][0])
        line += f'; TESS sectors {used} ({np.ptp(t):.0f} d): z {zz[0]:.1f} at the catalogue period, {zz[1]:.1f} at ZTF\'s'
    print(line, flush=True)
