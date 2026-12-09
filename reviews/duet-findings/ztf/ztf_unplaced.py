"""The probable rows that no outside check places (novelty/probable-checks.csv: no placement and not off target),
searched in ZTF DR23 with ztf_eclipse_check.py's test unchanged, at any brightness and depth (that script's sample
needs G 12.5-17 and a tabled depth >= 20 ppt, and these rows fall outside it): every row at dec > -30 with a period.
Period search +-1e-4 P (and +-1e-3 P for rows not seen), box 0.02-0.10 P, 40 trial periods; the TESS-epoch test
where the timing sweeps give one. A row is placed by ZTF on 'eclipse on target' with no neighbour that could make
the depth also eclipsing. For each placed row (`refine`) z of the best box at ZTF's best width is traced over
+-2e-3 P about the catalogue period (ztf_period_refine.py's step, 0.01 f P^2 / span), with the range within 1 of
its maximum as ZTF's period error, and the QLP light curve (novelty/dr4_eb_period_check.py) is searched at the
catalogue and ZTF periods.
Run from the repository root: python3 reviews/duet-findings/ztf/ztf_unplaced.py [refine]
Needs numpy, pandas, pyarrow, fsspec, aiohttp, astropy-healpix (network). Writes ztf-unplaced.csv, ztf-unplaced-refine.csv
and ztf-unplaced-output.txt here."""
import os, sys, importlib.util, concurrent.futures as cf
from types import SimpleNamespace
import numpy as np, pandas as pd
HERE = 'reviews/duet-findings/ztf/'
spec = importlib.util.spec_from_file_location('zec', HERE + 'ztf_eclipse_check.py')
Z = importlib.util.module_from_spec(spec); sys.modules['zec'] = Z; a_ = sys.argv; sys.argv = a_[:1] + ['summary-none']; spec.loader.exec_module(Z); sys.argv = a_
OUT = []
def P_(s=''): print(s, flush=True); OUT.append(s)


def one_wide(r):
    Z.REL = 1e-3
    return Z.one(r)


def main():
    pc = pd.read_csv('reviews/duet-findings/novelty/probable-checks.csv')
    z0 = set(pd.read_csv(HERE + 'ztf-eclipse-check-probable.csv').row_id)   # placed only by this pass still counts as unplaced here
    un = pc[((pc.n_on == 0) | ((pc.on == 'ztf') & ~pc.review_id.isin(z0))) & ~pc.off_target.astype(bool)].review_id
    d = pd.read_csv('catalogue/systems-table.csv')
    d['dep'] = pd.to_numeric(d.primary_depth_ppt.astype(str).str.replace('~', '').str.split('–').str[0], errors='coerce')
    d['primary_duration_h'] = pd.to_numeric(d.primary_duration_h, errors='coerce')
    s = d[d.row_id.isin(un)]
    P_(f'{len(un)} unplaced probable rows; {len(s)} in the systems table; at dec > -30 with a period: '
       f'{int(((s.dec_deg > -30) & s.eclipse_period_d.notna()).sum())}')
    s = s[(s.dec_deg > -30) & s.eclipse_period_d.notna()].assign(t0=lambda x: x.row_id.map(Z.epochs()))
    recs = [SimpleNamespace(**r) for r in s.to_dict('records')]
    with cf.ProcessPoolExecutor(6) as ex:
        res = list(ex.map(Z.one, recs))
    ns = [r for r, o in zip(recs, res) if o.get('verdict') == 'not seen']
    with cf.ProcessPoolExecutor(6) as ex:
        wide = {o['row_id']: o for o in ex.map(one_wide, ns)}
    rows = []
    for o in res:
        o = dict(o, search='1e-4')
        if o['row_id'] in wide and wide[o['row_id']].get('verdict', '').startswith('eclipse on'):
            o = dict(wide[o['row_id']], search='1e-3')
        rows.append(o)
    out = pd.DataFrame(rows).merge(s[['row_id', 'dec_deg', 'gaia_g_mag', 'tess_mag', 'primary_duration_h']], on='row_id')
    out.to_csv(HERE + 'ztf-unplaced.csv', index=False)
    for _, o in out.sort_values('row_id').iterrows():
        P_(f"{o.row_id} (TIC {o.tic}; G {o.gaia_g_mag}, T {o.tess_mag}, dec {o.dec_deg:+.1f}; P {o.P}; TESS {o.tess_depth_ppt} ppt): "
           f"{o.verdict}; {o.get('n_pts', np.nan):.0f} points, z {o.get('z', np.nan)}, p_trial {o.get('p_trial', np.nan)}, "
           f"ZTF depth {o.get('ztf_depth_ppt', np.nan)} ppt, box noise {o.get('box_noise_ppt', np.nan)} ppt, best P {o.get('P_best', np.nan)}, "
           f"search {o.search}" + (f"; at the TESS epoch {o.depth_at_t0_ppt} +- {o.err_at_t0_ppt} ppt" if pd.notna(o.get('t0', np.nan)) else '')
           + (f"; neighbour {o.nb_sep}\" r {o.nb_rmag} z {o.nb_z}" if pd.notna(o.get('nb_sep', np.nan)) else ''))
    P_(f"\nplaced on the target by ZTF: {', '.join(out[out.verdict == 'eclipse on target'].row_id) or 'none'}")
    open(HERE + 'ztf-unplaced-output.txt', 'w').write('\n'.join(OUT) + '\n')


def refine():
    ch = importlib.util.spec_from_file_location('ch', 'reviews/duet-findings/novelty/dr4_eb_period_check.py')
    CH = importlib.util.module_from_spec(ch); ch.loader.exec_module(CH); tgf = CH.tgf
    u = pd.read_csv(HERE + 'ztf-unplaced.csv'); u = u[u.verdict == 'eclipse on target']
    cat = pd.read_csv('catalogue/systems-table.csv').set_index('row_id')
    lines = [l for l in open(HERE + 'ztf-unplaced-output.txt').read().splitlines() if not l.startswith('refine ')]
    rec = []
    for r in u.itertuples():
        c = cat.loc[r.row_id]
        src = [x for x in Z.group(Z.zl.lightcurves(c.ra_deg, c.dec_deg, 30.0)) if x['sep'] < 2][0]
        P0 = c.eclipse_period_d; f = r.box_d / r.P_best; span = np.ptp(src['t']); step = 0.01 * f * P0 * P0 / span
        Ps = np.arange(P0 * (1 - 2e-3), P0 * (1 + 2e-3), step)
        z = np.array([Z.scan(src['t'], src['y'], P, [f])[0] for P in Ps]); k = np.isfinite(z); zm = np.nanmax(z)
        ok = Ps[k][z[k] >= zm - 1]; Pz = Ps[np.nanargmax(z)]
        zc = Z.scan(src['t'], src['y'], P0, [f])[0]
        t, y, used = CH.lightcurve(int(c.tic)); tz = ''
        if t is not None:
            zz = []
            for P in (P0, Pz):
                tgf.DUR = [0.1, 0.2, 0.35, 0.6] if P > 4 else [g * P for g in (0.03, 0.06, 0.1, 0.15)]
                zz.append(tgf.scan(t, y, P)[0][0])
            tz = f'; TESS sectors {used} ({np.ptp(t):.0f} d): z {zz[0]:.1f} at the catalogue period, {zz[1]:.1f} at ZTF\'s'
        lines.append(f'refine {r.row_id}: ZTF {len(src["t"])} points over {span:.0f} d, P {Pz:.6f} d (z {zm:.1f}; within 1 of max '
                     f'{ok.min():.6f}-{ok.max():.6f}; z {zc:.1f} at the catalogue period {P0:.6f} d, {(Pz / P0 - 1) * 1e6:+.0f} ppm){tz}')
        print(lines[-1], flush=True)
        rec.append(dict(row_id=r.row_id, P_cat=P0, z_cat=round(zc, 1), P_ztf=round(Pz, 6), P_lo=round(ok.min(), 6), P_hi=round(ok.max(), 6),
                        z_max=round(zm, 1), n_pts=len(src['t'])))
    pd.DataFrame(rec).to_csv(HERE + 'ztf-unplaced-refine.csv', index=False)
    open(HERE + 'ztf-unplaced-output.txt', 'w').write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    refine() if sys.argv[1:2] == ['refine'] else main()
