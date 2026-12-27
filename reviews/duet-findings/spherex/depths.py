"""How much of each star's light is missing in every SPHEREx image, against the star's own spectrum from its other images: a table of one line per image (~/.cache/duet-spherex/ratio.parquet).
A star's light at a wavelength is predicted by a local straight line in log light through its out-of-eclipse images on the same detector within about one channel (tricube weights, two rounds of outlier rejection, itself left out).
What all stars show alike by place on the detector (24 x 24 cells) and by place within a pixel is then taken out, and the prediction made again.
Run from the repository root:  python3 reviews/duet-findings/spherex/depths.py [singles]"""
import os; os.environ['OMP_NUM_THREADS'] = '1'
import sys, glob, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D)
C = os.path.expanduser('~/.cache/duet-spherex/'); H = {1: .022, 2: .022, 3: .022, 4: .025, 5: .009, 6: .009}


def predict(lu, y, w0, h):
    """local-linear prediction of y at every lu from the others with weight w0; its error and the number of images used"""
    n = len(y); d = lu[None] - lu[:, None]; w = w0.copy(); out = None
    for it in range(3):
        K = np.clip(1 - np.abs(d / h) ** 3, 0, 1) ** 3 * w[None]; np.fill_diagonal(K, 0); S0, S1, S2 = K.sum(1), (K * d).sum(1), (K * d * d).sum(1); T0, T1 = K @ y, (K * d) @ y
        det = S0 * S2 - S1 ** 2; lin = det > 1e-3 * S0 * S2 + 1e-30; p = np.where(lin, (S2 * T0 - S1 * T1) / np.where(lin, det, 1), T0 / np.maximum(S0, 1e-9)); neff = S0 ** 2 / np.maximum((K ** 2).sum(1), 1e-12)
        r = y - p; s = 1.4826 * np.median(np.abs(r[w0 > 0])) if (w0 > 0).sum() > 4 else np.nan; w = w0 * (np.abs(r) < 4 * s) if s == s else w0
    return p, neff, s


def star(g):
    f = g.a2.values / g['corr'].values; y = np.log(np.clip(f, 1e-6, None)); lu = np.log(g.um.values); p = np.full(len(g), np.nan); n = p.copy(); s = p.copy()
    for d in range(1, 7):
        k = np.flatnonzero((g.det.values == d))
        if len(k) < 12: continue
        p[k], n[k], s[k] = predict(lu[k], y[k], (g.out.values[k] & (f[k] > 0)).astype(float), H[d])
    return pd.DataFrame(dict(lp=p, neff=n, sc=s, r=y - p), index=g.index)


def _stars(G): return pd.concat([star(g) for g in G])


def ratios(D):
    G = [g for _, g in D.groupby('row_id', sort=False)]; B = [G[i:i + 12] for i in range(0, len(G), 12)]
    with ProcessPoolExecutor(4) as ex: return pd.concat(ex.map(_stars, B)).loc[D.index]


def patterns(D, z):
    """median residual by detector cell, then by place in the pixel; both as factors"""
    k = D.out & (np.abs(z.r) < .15) & (z.neff > 4) & (z.sc < .06); cell = (D.det.astype(int) * 10000 + (D.px // 85).astype(int) * 100 + (D.py // 85).astype(int)); m = z.r[k].groupby(cell[k]).agg(['median', 'size']); m = m['median'] * m['size'] / (m['size'] + 12); c = cell.map(m).fillna(0)
    sub = D.det.astype(int) * 100 + ((D.px + .5) % 1 * 8).astype(int) * 10 + ((D.py + .5) % 1 * 8).astype(int); q = (z.r - c)[k].groupby(sub[k]).median(); return np.exp(c + sub.map(q).fillna(0)), m, q


def table(kind='rows'):
    if kind == 'singles': D = pd.read_parquet(C + 'singles.parquet'); D['out'] = True; T = None
    else:
        D = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(C + 'light/*.parquet'))]); T = pd.read_csv(C + 'targets.csv').set_index('row_id'); t = D.row_id.map(T.T_h / 24 / T.P); sp = D.row_id.map(T.sp.where((T.sp > .02) & (T.sp < .98), .5)); D['x1'] = ((D.ph + .5) % 1 - .5) / t; D['x2'] = ((D.ph - sp + .5) % 1 - .5) / t; D['out'] = (D.x1.abs() > .62) & (D.x2.abs() > .62)
    D = D[D.a2.notna() & (D.worst < .5) & (D.cx.abs() < .8) & (D.cy.abs() < .8)].reset_index(drop=True); D['corr'] = 1.; return D


if __name__ == '__main__':
    kind = 'singles' if 'singles' in sys.argv else 'rows'; D = table(kind); print(len(D), D.row_id.nunique())
    z = ratios(D)
    for it in range(2):
        c, m, q = patterns(D.assign(corr=1.), z.assign(r=z.r + np.log(D['corr']))); print('pattern sizes', it, round(m.std(), 4), round(q.std(), 4), 'scatter', (z.r[D.out & (z.neff > 4)].groupby(D.det).apply(lambda v: 1.4826 * np.median(np.abs(v)))).round(4).to_dict()); D['corr'] = c.values; z = ratios(D)
    print('after', (z.r[D.out & (z.neff > 4)].groupby(D.det).apply(lambda v: 1.4826 * np.median(np.abs(v)))).round(4).to_dict()); print('by place in pixel:', q.unstack().shape if False else q.groupby(q.index // 100).apply(lambda v: v.values.reshape(-1)[:].std()).round(4).to_dict())
    pd.concat([D, z], axis=1).to_parquet(C + ('ratio-singles.parquet' if kind == 'singles' else 'ratio.parquet'))
