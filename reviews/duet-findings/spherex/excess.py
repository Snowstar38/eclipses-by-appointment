"""Stars that shine too brightly at 3-5 um for their own light at 0.75-2.4 um: warm dust, or a much cooler star.
Each row's spectrum outside eclipse (102 colours) is set beside the 40 rows most like it at 0.75-2.4 um; the ratio to their middle beyond 2.6 um, with a straight line through the nearer colours taken out, is the excess.
Run from the repository root:  python3 reviews/duet-findings/spherex/excess.py > reviews/duet-findings/spherex/excess-output.txt   (writes spectra.npz, excess.csv)"""
import os; os.environ['OMP_NUM_THREADS'] = '1'
import sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
from concurrent.futures import ProcessPoolExecutor
D = os.path.dirname(os.path.abspath(__file__)); C = os.path.expanduser('~/.cache/duet-spherex/'); sys.path.insert(0, D); from library import spectrum, GRID


def one(a):
    r, um, f = a; o = spectrum(um, f); k = np.isfinite(o); return (r, np.interp(np.arange(len(GRID)), np.flatnonzero(k), o[k]) if k.mean() > .8 else None, len(um))


if __name__ == '__main__':
    R = pd.read_parquet(C + 'ratio.parquet', columns=['row_id', 'um', 'a2', 'corr', 'out', 'r', 'sc']); R = R[R.out & (R.r.abs() < .25)]
    with ProcessPoolExecutor(4) as ex: S = [s for s in ex.map(one, [(r, g.um.values, (g.a2 / g['corr']).values) for r, g in R.groupby('row_id') if len(g) > 150], chunksize=30) if s[1] is not None]
    I = np.array([s[0] for s in S]); L = np.array([s[1] for s in S]); np.savez_compressed(D + '/spectra.npz', row=I, grid=GRID, loglight=L.astype('f4')); T = pd.read_csv(C + 'targets.csv').set_index('row_id'); b = GRID < 2.4; N = L - L[:, (GRID > 1.5) & (GRID < 1.75)].mean(1)[:, None]; O = []
    W = {'3.1-3.8': (GRID > 3.1) & (GRID < 3.81), '3.85-4.25': (GRID > 3.84) & (GRID < 4.25), '4.3-4.95': (GRID > 4.3) & (GRID < 4.95)}; sw = 1 / np.array([.03] * len(GRID))[b]
    for i in range(len(I)):
        d = (((N[:, b] - N[i, b]) * sw) ** 2).mean(1); j = np.argsort(d)[1:41]; m = np.median(N[j], 0); z = N[i] - m; s = 1.4826 * np.median(np.abs(N[j] - m), 0); q = [z[w].mean() for w in W.values()]; Q = [1.4826 * np.median(np.abs((N[j] - m)[:, w].mean(1) - np.median((N[j] - m)[:, w].mean(1)))) for w in W.values()]; O.append([I[i], np.sqrt(d[j]).mean()] + q + Q)
    z = pd.DataFrame(O, columns=['row_id', 'dist', 'x3', 'x4', 'x46', 's3', 's4', 's46']).set_index('row_id').join(T[['G', 'P', 'depth', 'tic']]); z['flux46'] = np.exp(L[:, W['4.3-4.95']].mean(1)); z['hi'] = np.minimum.reduce([z.x3 / z.s3.clip(.01), z.x4 / z.s4.clip(.015), z.x46 / z.s46.clip(.02)]); z.round(4).to_csv(D + '/excess.csv')
    print(len(z), 'spectra; spread of the excess at', {k: round(1.4826 * np.median(np.abs(z[c])), 3) for k, c in zip(W, ('x3', 'x4', 'x46'))}); print('brightest beyond their like:'); print(z[(z.hi > 3.5) & (z.dist < 3)].sort_values('hi', ascending=False).round(3).head(40).to_string()); print('faintest:'); z['lo'] = np.maximum.reduce([z.x3 / z.s3.clip(.01), z.x4 / z.s4.clip(.015), z.x46 / z.s46.clip(.02)]); print(z[z.lo < -4].sort_values('lo').round(3).head(12).to_string())
