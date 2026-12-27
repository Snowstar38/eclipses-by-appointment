"""Second eclipses for the rows that TESS has seen eclipse once and whose tabled period is Gaia's own (host-table/gaia-only-periods.csv, the 79 it left open).
SPHEREx (2025-26), NEOWISE (2013-24) and ZTF (2018-23) are asked together, at every period within 5 sigma of Gaia's, whether the star was down in the eclipses that follow from TESS's one: the tabled trapezoid at 0.7-1.2 of its depth and 0.9-1.1 of its length.
Where TESS has also timed the other star's eclipse (20 ppt or more) the search asks for both; MORE adds one cut by a gap in sector 69 and one from the 2025 image cubes.
Control: the same search with TESS's eclipse moved to 24 other phases of the orbit.
Steps: fetch survey K N    ZTF or NEOWISE light of the K-th of N shares (wise about 10 s a row)
       solve              single-eclipses.csv, one line a row: best period, its error, each survey's gain in chi2, the next best and the best of the controls
Run from the repository root:  python3 reviews/duet-findings/spherex/single_eclipses.py <step>   (after depths.py)"""
import os; os.environ['OMP_NUM_THREADS'] = '1'
import sys, re, glob, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
D = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [D, D + '/../infrared', D + '/../ztf']; import depths as Q
C = os.path.expanduser('~/.cache/duet-spherex/'); O = C + 'others/'


MORE = dict(R4727=(3201.643, .24), R3837=(4182.732, .20))


def rows():
    d = pd.read_csv(D + '/../host-table/gaia-only-periods.csv'); d = d[~(d.n_hit > 0)].set_index('row_id'); T = pd.read_csv(C + 'targets.csv').set_index('row_id'); d = d[d.index.isin(T.index)].join(T[['ra', 'dec', 'T_h', 'depth', 'sp', 'G']]); r = d.depths.str.extract(r'reference (\d+\.\d+) (-?\d+)').astype(float); d['T0'], d['dep'] = r[0], r[1] / 1e3; o = d.depths.str.extract(r'other (\d+\.\d+) (-?\d+)').astype(float); d['T2'], d['dep2'] = o[0].where(o[1] >= 20), o[1].where(o[1] >= 20) / 1e3
    for k, v in MORE.items(): d.loc[k, ['T2', 'dep2']] = v
    return d[d['T0'].notna() & (d.dep > .02)]


def survey(r):
    """(name, time, share missing, error) of every survey's light"""
    A = []; g = R[R.row_id == r].copy(); g['out'] = True; z = Q.star(g); s = np.maximum(z.sc.values, .012) * np.sqrt(1 + 1 / z.neff.clip(1).values); k = (z.neff.values > 2) & (z.sc.values < .1) & (g.worst.values < .5); A.append(('spherex', g.t.values[k], 1 - np.exp(z.r.values[k]), s[k])); w = W[W.row_id == r]
    if len(w):
        y, v = 0, 0
        for b in ('w1', 'w2'): m = w[b + 'mpro'] - w[b + 'mpro'].median(); u = (1 / np.hypot(w[b + 'sigmpro'], .01) ** 2).where(m.notna(), 0).fillna(0); y = y + (m * u).fillna(0); v = v + u
        y = 1 - 10 ** (-.4 * (y / v)); y = (y - y.median()).values; s = np.maximum((1 / np.sqrt(v)).values, 1.4826 * np.nanmedian(np.abs(y))); k = np.isfinite(y) & np.isfinite(s); A.append(('neowise', w.btjd.values[k], y[k], s[k]))
    if os.path.exists(O + f'ztf-{r}.csv'):
        for _, q in pd.read_csv(O + f'ztf-{r}.csv').groupby('src'):
            if len(q) > 24: y = 1 - 10 ** (-.4 * (q.mag - q.mag.median())); A.append(('ztf', q.btjd.values, y.values, np.full(len(q), max(1.4826 * np.median(np.abs(y)), .006))))
    return A


def search(A, P, T0, Th, dep, scales, T2=np.nan, dep2=np.nan):
    best = (-1e9,)
    for a, c in scales:
        G = {}
        for nm, t, y, s in A:
            g = np.empty(len(P)); n = np.minimum((y / s) ** 2, 49)
            for i in range(0, len(P), 500):
                p = P[i:i + 500, None]; x = (((t[None] - T0) / p + .5) % 1 - .5) * p / (Th * c); m = dep * a * np.clip((.5 - np.abs(x)) / .35, 0, 1)
                if T2 == T2: x = (((t[None] - T2) / p + .5) % 1 - .5) * p / (Th * c); m = np.maximum(m, dep2 * a * np.clip((.5 - np.abs(x)) / .35, 0, 1))
                g[i:i + 500] = (n[None] - np.minimum(((y[None] - m) / s) ** 2, 49)).sum(1)
            G[nm] = G.get(nm, 0) + g
        s = sum(G.values()); i = int(s.argmax())
        if s[i] > best[0]: best = (s[i], i, a, c, G, s)
    return best


def solve(r):
    q = d.loc[r]; A = [a for a in survey(r) if len(a[1])]
    if not A: return dict(row_id=r)
    Th = q.T_h / 24; span = max(np.abs(t - q['T0']).max() for _, t, _, _ in A); step = Th / 10 / (span / q.gaia); P = np.arange(q.gaia - 5 * q.gaia_err, q.gaia + 5 * q.gaia_err, step); P = P if len(P) < 12000 else np.linspace(P[0], P[-1], 12000)
    v, i, a, c, G, s = search(A, P, q['T0'], Th, q.dep, [(a, c) for a in (.7, .85, 1, 1.2) for c in (.9, 1., 1.1)], q.T2, q.dep2); near = np.abs(P - P[i]) < 3 * Th / (span / q.gaia); ok = np.abs(P - P[i]) < 2 * Th / (span / q.gaia); good = P[ok & (s > v - 4)]; two = s[~near].max() if (~near).any() else np.nan
    n, last = {}, {}
    for nm, t, y, e in A: [n.setdefault(nm, set()).update((j,) + (int(v),) for v in np.round((t[np.abs(((t - T) / P[i] + .5) % 1 - .5) * P[i] < .35 * Th * c] - T) / P[i])) for j, T in enumerate((q['T0'], q.T2)) if T == T]
    f = np.linspace(.08, .92, 24); ctl = sorted(search(A, P, q['T0'] + z * q.gaia, Th, q.dep, [(a, c)], q.T2 + z * q.gaia, q.dep2)[0] for z in f)
    return dict(row_id=r, gaia=q.gaia, gaia_err=q.gaia_err, P=P[i], P_err=max(np.ptp(good) / 2, step / 2), sigma=(P[i] - q.gaia) / q.gaia_err, T0=q['T0'], T2=q.T2, T_h=q.T_h, depth=q.dep, gain=v, second=two, control=ctl[-1], control2=ctl[-3], depth_x=a, length_x=c, **{f'{nm}': G[nm][i] for nm in G}, **{f'n_{nm}': len(n[nm]) for nm in n})


if sys.argv[1:2] == ['fetch']:
    d = rows(); L = list(d.index)[int(sys.argv[3])::int(sys.argv[4])]; os.makedirs(O, exist_ok=True)
    if sys.argv[2] == 'wise': import neowise; neowise.fetch(L, 12).to_csv(O + f'wise-{sys.argv[3]}-{sys.argv[4]}.csv', index=False)
    else:
        import ztf_lc; ztf_lc.partitions()
        for r in L:
            if d.dec[r] > -29: q = ztf_lc.lightcurves(d.ra[r], d.dec[r]); q and pd.concat([pd.DataFrame(dict(btjd=np.array(z['t']) + 69.2 / 86400, mag=np.array(z['mag']), src=i)) for i, z in enumerate(q)]).to_csv(O + f'ztf-{r}.csv', index=False)
elif __name__ == '__main__' or True:
    d = rows(); R = pd.read_parquet(C + 'ratio.parquet'); R = R[R.row_id.isin(d.index)]; W = pd.concat([pd.read_csv(f) for f in glob.glob(O + 'wise-*.csv')]).drop_duplicates()
    if __name__ == '__main__':
        with ProcessPoolExecutor(4) as ex: z = pd.DataFrame(list(ex.map(solve, d.index)))
        z['clear'] = (z.gain > 30) & (z.gain > 2 * z.second.clip(0)) & (z.gain > 1.5 * z.control.clip(0)); z.round(6).to_csv(D + '/single-eclipses.csv', index=False); pd.set_option('display.width', 250); print(len(z), 'rows;', z.clear.sum(), 'with one clear period'); print(z[z.gain > 20].sort_values(['clear', 'gain'], ascending=False).drop(columns=['gaia_err', 'T0', 'T2', 'control2', 'depth_x', 'length_x', 'depth']).round(4).to_string(index=False))
